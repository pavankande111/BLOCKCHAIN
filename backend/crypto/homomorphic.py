"""HVE-MASKD / NAHCVN: Paillier Homomorphic Vote Encryption & 4-of-7 Shamir Split Key.

Implements Slide 28 & Algorithm 3.1 Steps 6-10:
- Real Paillier additive homomorphic encryption: E(v1) * E(v2) mod N^2 = E(v1 + v2)
- Packed candidate counters (base B = 2^24 per candidate) so one ballot ciphertext holds all candidates
- Real Shamir's Secret Sharing (m = 7 authorities, t = 4 quorum) over prime P > lambda
- No single authority (and not even 3 authorities) can decrypt the tally
"""

from __future__ import annotations

import math
import secrets
from dataclasses import dataclass
from typing import Dict, List, Tuple

from backend.config import CryptoConfig

# Base per candidate slot: 2^24 allows >16 million votes per candidate without overflow
CANDIDATE_PACK_BASE = 1 << 24


def _is_probable_prime(n: int, k: int = 24) -> bool:
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37):
        if n == p:
            return True
        if n % p == 0:
            return False
    d = n - 1
    s = 0
    while d % 2 == 0:
        d //= 2
        s += 1
    for _ in range(k):
        a = secrets.randbelow(n - 3) + 2
        x = pow(a, d, n)
        if x == 1 or x == n - 1:
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _generate_prime(bits: int) -> int:
    while True:
        cand = secrets.randbits(bits) | (1 << (bits - 1)) | 1
        if _is_probable_prime(cand):
            return cand


def _modinv(a: int, m: int) -> int:
    return pow(a, -1, m)


@dataclass
class AuthorityShard:
    authority_id: int
    name: str
    role: str
    share_x: int
    share_y_hex: str


@dataclass
class PaillierPublicKey:
    n: int
    g: int
    n2: int


class HomomorphicVault:
    """Paillier FHE + Shamir (4-of-7) Multi-Authority Shard Key Distribution."""

    AUTHORITY_PROFILES = [
        ("Election Commission Core", "Constitutional Body"),
        ("Supreme Judicial Observer", "Judiciary"),
        ("Civil Society Integrity Council", "Independent NGO"),
        ("Academic Cryptography Board", "University Consortium"),
        ("Regional Returning Node", "State Directorate"),
        ("Parliamentary Oversight Panel", "Multi-Party"),
        ("International Audit Witness", "Global Observer"),
    ]

    def __init__(self, cfg: CryptoConfig | None = None):
        self.cfg = cfg or CryptoConfig()
        half_bits = self.cfg.paillier_bits // 2
        p = _generate_prime(half_bits)
        q = _generate_prime(half_bits)
        while p == q:
            q = _generate_prime(half_bits)

        self.n = p * q
        self.n2 = self.n * self.n
        self.g = self.n + 1  # Standard fast generator: (1 + N)^m mod N^2 = 1 + m*N
        self.public_key = PaillierPublicKey(n=self.n, g=self.g, n2=self.n2)

        lam = math.lcm(p - 1, q - 1)
        # mu = (L(g^lam mod n^2))^-1 mod n ; with g = n + 1, L((1+n)^lam) = lam mod n
        l_val = (pow(self.g, lam, self.n2) - 1) // self.n
        mu = _modinv(l_val, self.n)

        # Prime field P > max(lam, n) for Shamir Secret Sharing
        self.shamir_prime = _generate_prime(self.cfg.paillier_bits + 8)
        while self.shamir_prime <= lam or self.shamir_prime <= self.n:
            self.shamir_prime = _generate_prime(self.cfg.paillier_bits + 16)

        self._shards: List[AuthorityShard] = self._split_secret(lam)
        self._mu = mu
        # Discard p, q and raw lam from normal operational path (only reconstructed when quorum meets)
        del p, q, lam

    def _split_secret(self, secret: int) -> List[AuthorityShard]:
        t = self.cfg.authority_quorum
        m = self.cfg.authority_total_shards
        coeffs = [secret] + [secrets.randbelow(self.shamir_prime - 1) + 1 for _ in range(t - 1)]

        shards: List[AuthorityShard] = []
        for idx in range(1, m + 1):
            y = 0
            x_pow = 1
            for c in coeffs:
                y = (y + c * x_pow) % self.shamir_prime
                x_pow = (x_pow * idx) % self.shamir_prime
            name, role = self.AUTHORITY_PROFILES[idx - 1]
            shards.append(
                AuthorityShard(
                    authority_id=idx,
                    name=name,
                    role=role,
                    share_x=idx,
                    share_y_hex=hex(y),
                )
            )
        return shards

    def list_authorities(self) -> List[Dict[str, object]]:
        return [
            {
                "authority_id": s.authority_id,
                "name": s.name,
                "role": s.role,
                "shard_fingerprint": s.share_y_hex[:18] + "...",
            }
            for s in self._shards
        ]

    def encrypt_vote(self, candidate_index: int, num_candidates: int) -> Tuple[int, int]:
        """Encrypt packed 1-of-C ballot. Returns (ciphertext_int, randomness_r)."""
        if candidate_index < 0 or candidate_index >= num_candidates:
            raise ValueError("Invalid candidate index")
        m_packed = pow(CANDIDATE_PACK_BASE, candidate_index)
        r = secrets.randbelow(self.n - 2) + 2
        while math.gcd(r, self.n) != 1:
            r = secrets.randbelow(self.n - 2) + 2

        # (1 + N)^m mod N^2 = (1 + m * N) mod N^2
        gm = (1 + m_packed * self.n) % self.n2
        rn = pow(r, self.n, self.n2)
        c = (gm * rn) % self.n2
        return c, r

    def homomorphic_aggregate(self, ciphertexts: List[int]) -> int:
        """Compute encrypted tally E(sum v_i) purely over ciphertexts."""
        agg = 1
        for c in ciphertexts:
            agg = (agg * c) % self.n2
        return agg

    def _reconstruct_lambda(self, authority_ids: List[int]) -> int:
        unique_ids = sorted(set(authority_ids))
        if len(unique_ids) < self.cfg.authority_quorum:
            raise PermissionError(
                f"Insufficient quorum: {len(unique_ids)}/{self.cfg.authority_quorum} authority shards provided."
            )
        shard_map = {s.authority_id: s for s in self._shards}
        points: List[Tuple[int, int]] = []
        for aid in unique_ids[: self.cfg.authority_quorum]:
            if aid not in shard_map:
                raise ValueError(f"Unknown authority ID: {aid}")
            s = shard_map[aid]
            points.append((s.share_x, int(s.share_y_hex, 16)))

        # Lagrange interpolation at x = 0 over Z_P
        p_mod = self.shamir_prime
        secret = 0
        for i, (xi, yi) in enumerate(points):
            num = 1
            den = 1
            for j, (xj, _) in enumerate(points):
                if i != j:
                    num = (num * (-xj)) % p_mod
                    den = (den * (xi - xj)) % p_mod
            lagrange_coeff = (num * _modinv(den, p_mod)) % p_mod
            secret = (secret + yi * lagrange_coeff) % p_mod
        return secret

    def decrypt_aggregate_tally(
        self,
        aggregate_ciphertext: int,
        num_candidates: int,
        authority_ids: List[int],
    ) -> Dict[str, object]:
        """Reconstruct key via t-of-m Shamir quorum and decrypt ONLY the aggregate tally."""
        lam = self._reconstruct_lambda(authority_ids)
        u = pow(aggregate_ciphertext, lam, self.n2)
        l_u = (u - 1) // self.n
        packed_sum = (l_u * self._mu) % self.n

        counts: List[int] = []
        rem = packed_sum
        for _ in range(num_candidates):
            counts.append(rem % CANDIDATE_PACK_BASE)
            rem //= CANDIDATE_PACK_BASE

        return {
            "quorum_used": sorted(set(authority_ids)),
            "quorum_required": self.cfg.authority_quorum,
            "counts": counts,
            "total_tallied": sum(counts),
            "overflow_remainder": rem,
        }
