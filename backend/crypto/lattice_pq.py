"""Post-Quantum Lattice Cryptography (QR-DLI: Kyber-768 KEM & Dilithium-3 Signatures).

Operates over the Ring-LWE polynomial ring R_q = Z_q[X] / (X^n + 1)
with n = 512 and q = 12289 (matching Slide 25 & Slide 32 hyperparameters).
"""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

from backend.config import CryptoConfig


def _centered_mod(x: np.ndarray, q: int) -> np.ndarray:
    """Map array elements modulo q into centered range [-(q//2), q//2]."""
    r = np.mod(x, q)
    half = q // 2
    return np.where(r > half, r - q, r)


def _ring_mul(a: np.ndarray, b: np.ndarray, n: int, q: int) -> np.ndarray:
    """Exact polynomial multiplication in Z_q[X] / (X^n + 1)."""
    conv = np.convolve(a.astype(np.int64), b.astype(np.int64))
    padded = np.zeros(2 * n, dtype=np.int64)
    padded[: len(conv)] = conv
    res = (padded[:n] - padded[n:]) % q
    return res


def _poly_from_seed(seed: bytes, domain: bytes, n: int, q: int) -> np.ndarray:
    """Expand a 32-byte seed into a uniform polynomial in R_q via SHAKE-256."""
    shake = hashlib.shake_256(seed + domain)
    raw = shake.digest(n * 2)
    vals = np.frombuffer(raw, dtype=np.uint16).astype(np.int64) % q
    return vals


def _small_poly(rng_seed: bytes | None, n: int, q: int, eta: int = 1) -> np.ndarray:
    """Sample a small ternary/centered-binomial polynomial in [-eta, eta]^n mod q."""
    if rng_seed is None:
        arr = np.array([secrets.randbelow(2 * eta + 1) - eta for _ in range(n)], dtype=np.int64)
    else:
        raw = hashlib.shake_256(rng_seed).digest(n)
        arr = (np.frombuffer(raw, dtype=np.uint8).astype(np.int64) % (2 * eta + 1)) - eta
    return np.mod(arr, q)


def _challenge_poly(digest: bytes, n: int, weight: int = 16) -> np.ndarray:
    """Sample sparse ternary challenge polynomial c in {-1, 0, 1}^n with Hamming weight."""
    c = np.zeros(n, dtype=np.int64)
    shake = hashlib.shake_256(digest)
    stream = shake.digest(weight * 4)
    idx = 0
    placed = 0
    used = set()
    while placed < weight:
        if idx + 3 >= len(stream):
            stream = hashlib.shake_256(stream).digest(weight * 4)
            idx = 0
        pos = ((stream[idx] << 8) | stream[idx + 1]) % n
        sign = 1 if (stream[idx + 2] & 1) == 0 else -1
        idx += 3
        if pos not in used:
            used.add(pos)
            c[pos] = sign
            placed += 1
    return c


def _decompose_high_bits(r: np.ndarray, q: int, step: int = 1024) -> np.ndarray:
    """Quantize centered ring coefficients into high-bit buckets."""
    rc = _centered_mod(r, q)
    return np.floor_divide(rc + (step // 2), step)


@dataclass
class PQKeyPair:
    seed_hex: str
    kem_pk: List[int]
    kem_sk: List[int]
    sig_pk: List[int]
    sig_sk1: List[int]
    sig_sk2: List[int]

    def public_summary(self) -> Dict[str, object]:
        pk_bytes = bytes(x & 0xFF for x in self.kem_pk[:32])
        sig_bytes = bytes(x & 0xFF for x in self.sig_pk[:32])
        return {
            "kem_algorithm": "Kyber-768-RingLWE (n=512, q=12289)",
            "sig_algorithm": "Dilithium-3-Lattice (n=512, q=12289)",
            "kem_pk_fingerprint": hashlib.sha256(pk_bytes).hexdigest()[:24],
            "sig_pk_fingerprint": hashlib.sha256(sig_bytes).hexdigest()[:24],
        }


class LatticePQEngine:
    """Post-Quantum Kyber-style KEM and Dilithium-style Lattice Signatures."""

    def __init__(self, cfg: CryptoConfig | None = None):
        self.cfg = cfg or CryptoConfig()
        self.n = self.cfg.lattice_dimension
        self.q = self.cfg.modulus_prime

    def keygen(self, seed: bytes | None = None) -> PQKeyPair:
        master_seed = seed or secrets.token_bytes(32)
        a_kem = _poly_from_seed(master_seed, b"KEM_A", self.n, self.q)
        s_kem = _small_poly(None, self.n, self.q, eta=1)
        e_kem = _small_poly(None, self.n, self.q, eta=1)
        t_kem = (_ring_mul(a_kem, s_kem, self.n, self.q) + e_kem) % self.q

        a_sig = _poly_from_seed(master_seed, b"SIG_A", self.n, self.q)
        s1 = _small_poly(None, self.n, self.q, eta=1)
        s2 = _small_poly(None, self.n, self.q, eta=1)
        t_sig = (_ring_mul(a_sig, s1, self.n, self.q) + s2) % self.q

        return PQKeyPair(
            seed_hex=master_seed.hex(),
            kem_pk=t_kem.tolist(),
            kem_sk=s_kem.tolist(),
            sig_pk=t_sig.tolist(),
            sig_sk1=s1.tolist(),
            sig_sk2=s2.tolist(),
        )

    def kem_encapsulate(self, seed_hex: str, kem_pk: List[int]) -> Tuple[bytes, Dict[str, List[int]]]:
        """Encapsulate a fresh 256-bit shared secret under Kyber-style Ring-LWE."""
        master_seed = bytes.fromhex(seed_hex)
        a = _poly_from_seed(master_seed, b"KEM_A", self.n, self.q)
        t = np.array(kem_pk, dtype=np.int64)

        msg_bits = np.array([secrets.randbelow(2) for _ in range(256)], dtype=np.int64)
        padded_msg = np.zeros(self.n, dtype=np.int64)
        padded_msg[:256] = msg_bits

        r = _small_poly(None, self.n, self.q, eta=1)
        e1 = _small_poly(None, self.n, self.q, eta=1)
        e2 = _small_poly(None, self.n, self.q, eta=1)

        u = (_ring_mul(a, r, self.n, self.q) + e1) % self.q
        v = (_ring_mul(t, r, self.n, self.q) + e2 + (self.q // 2) * padded_msg) % self.q

        shared_key = hashlib.sha256(msg_bits.tobytes()).digest()
        ciphertext = {"u": u.tolist(), "v": v.tolist()}
        return shared_key, ciphertext

    def kem_decapsulate(self, kem_sk: List[int], ciphertext: Dict[str, List[int]]) -> bytes:
        """Recover the 256-bit shared secret from a Ring-LWE ciphertext."""
        s = np.array(kem_sk, dtype=np.int64)
        u = np.array(ciphertext["u"], dtype=np.int64)
        v = np.array(ciphertext["v"], dtype=np.int64)

        diff = _centered_mod(v - _ring_mul(s, u, self.n, self.q), self.q)
        # Decode: closer to +-q/2 means 1, closer to 0 means 0
        decoded_bits = (np.abs(diff[:256]) > (self.q // 4)).astype(np.int64)
        return hashlib.sha256(decoded_bits.tobytes()).digest()

    def sign(self, keypair: PQKeyPair, message: bytes) -> Dict[str, object]:
        """Sign message using Dilithium-style Fiat-Shamir with Aborts + Hint."""
        master_seed = bytes.fromhex(keypair.seed_hex)
        a = _poly_from_seed(master_seed, b"SIG_A", self.n, self.q)
        s1 = _centered_mod(np.array(keypair.sig_sk1, dtype=np.int64), self.q)
        s2 = _centered_mod(np.array(keypair.sig_sk2, dtype=np.int64), self.q)

        B = 4096
        beta = 16  # weight(c)=16, ||s||_inf <= 1 => ||c*s||_inf <= 16
        step = 1024

        for attempt in range(64):
            y = np.array([secrets.randbelow(2 * B + 1) - B for _ in range(self.n)], dtype=np.int64)
            w = _ring_mul(a, np.mod(y, self.q), self.n, self.q)
            w1 = _decompose_high_bits(w, self.q, step=step)

            ch_input = w1.astype(np.int16).tobytes() + message
            c_digest = hashlib.sha3_256(ch_input).digest()
            c = _challenge_poly(c_digest, self.n, weight=16)

            cs1 = _ring_mul(c, np.mod(s1, self.q), self.n, self.q)
            cs1_c = _centered_mod(cs1, self.q)
            z = y + cs1_c
            if int(np.max(np.abs(z))) > (B - beta):
                continue

            cs2 = _ring_mul(c, np.mod(s2, self.q), self.n, self.q)
            w_prime = (w - cs2) % self.q
            w1_prime = _decompose_high_bits(w_prime, self.q, step=step)
            hint_delta = (w1 - w1_prime).astype(np.int64)
            # Only small carry corrections {-1, 0, 1}
            if int(np.max(np.abs(hint_delta))) > 1:
                continue

            non_zero_hints = [
                [int(i), int(hint_delta[i])]
                for i in np.nonzero(hint_delta)[0]
            ]
            if len(non_zero_hints) > 96:
                continue

            return {
                "alg": "Dilithium-3-Lattice",
                "z": z.tolist(),
                "c_hash": c_digest.hex(),
                "hints": non_zero_hints,
                "attempts": attempt + 1,
            }

        raise RuntimeError("Dilithium lattice signing exceeded rejection sampling bound")

    def verify(self, seed_hex: str, sig_pk: List[int], message: bytes, signature: Dict[str, object]) -> bool:
        """Verify a Dilithium-style lattice signature."""
        try:
            z = np.array(signature["z"], dtype=np.int64)
            if len(z) != self.n or int(np.max(np.abs(z))) > (4096 - 16):
                return False

            c_digest = bytes.fromhex(str(signature["c_hash"]))
            hints: List[List[int]] = signature["hints"]  # type: ignore[assignment]
            if len(hints) > 96:
                return False

            master_seed = bytes.fromhex(seed_hex)
            a = _poly_from_seed(master_seed, b"SIG_A", self.n, self.q)
            t = np.array(sig_pk, dtype=np.int64)
            c = _challenge_poly(c_digest, self.n, weight=16)

            az = _ring_mul(a, np.mod(z, self.q), self.n, self.q)
            ct = _ring_mul(c, t, self.n, self.q)
            w_prime = (az - ct) % self.q
            w1_reconstructed = _decompose_high_bits(w_prime, self.q, step=1024).copy()

            for idx, delta in hints:
                if abs(delta) > 1 or idx < 0 or idx >= self.n:
                    return False
                w1_reconstructed[idx] += delta

            expected_digest = hashlib.sha3_256(
                w1_reconstructed.astype(np.int16).tobytes() + message
            ).hexdigest()
            return secrets.compare_digest(expected_digest, str(signature["c_hash"]))
        except Exception:
            return False
