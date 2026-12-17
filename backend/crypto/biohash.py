"""QLTBBV Biometric BioHash & Quantum-Lattice Identity Module.

Implements Slide 32 & Algorithm 3.1 Steps 1-5:
- 256-feature biometric embedding
- Tokenized orthogonal projection -> irreversible 256-bit BioHash (Bh)
- Zero storage of raw biometrics
- Temporal trust diffusion Td(t) and lattice identity binding (Qenc)
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

from backend.config import CryptoConfig
from backend.crypto.lattice_pq import LatticePQEngine, PQKeyPair


@dataclass
class BiometricIdentity:
    voter_id: str
    enrolled_biohash_hex: str
    salt_hex: str
    enrolled_commitment: str  # SHA3-256(biohash || salt)
    qenc_fingerprint: str
    base_template: List[float]  # Held client-side by voter simulator only (never stored on ledger)


class BioHashEngine:
    """Generates irreversible BioHashes and evaluates temporal trust Td(t)."""

    def __init__(self, cfg: CryptoConfig | None = None, pq: LatticePQEngine | None = None):
        self.cfg = cfg or CryptoConfig()
        self.dim = self.cfg.biometric_feature_size
        self.pq = pq or LatticePQEngine(self.cfg)
        self._hadamard_base = self._build_normalized_hadamard(self.dim)

    @staticmethod
    def _build_normalized_hadamard(dim: int) -> np.ndarray:
        """Build orthonormal Sylvester-Hadamard matrix of power-of-2 dimension."""
        h = np.array([[1.0]], dtype=np.float64)
        while h.shape[0] < dim:
            h = np.block([[h, h], [h, -h]])
        return h / math.sqrt(dim)

    def _orthogonal_transform(self, vec: np.ndarray, voter_token_seed: bytes) -> np.ndarray:
        """Apply voter-specific orthonormal projection (signed permutation * Hadamard)."""
        rng_seed = int.from_bytes(hashlib.sha256(voter_token_seed).digest()[:8], "big")
        rng = np.random.default_rng(rng_seed)
        signs = rng.choice([-1.0, 1.0], size=self.dim)
        perm = rng.permutation(self.dim)
        return self._hadamard_base @ (vec[perm] * signs)

    def generate_raw_biometric(self, voter_id: str, noise_level: float = 0.0) -> np.ndarray:
        """Simulate a 256-dim biometric feature vector for a voter, with L2-scaled sensor noise."""
        seed = int.from_bytes(hashlib.sha256(f"RAW_BIO::{voter_id}".encode()).digest()[:8], "big")
        rng = np.random.default_rng(seed)
        base = rng.standard_normal(self.dim)
        base = base / (np.linalg.norm(base) + 1e-9)
        if noise_level > 0:
            noise_rng = np.random.default_rng()
            noise = noise_rng.standard_normal(self.dim)
            noise = (noise / (np.linalg.norm(noise) + 1e-9)) * noise_level
            vec = base + noise
            return vec / (np.linalg.norm(vec) + 1e-9)
        return base

    def compute_biohash(self, biometric_vector: np.ndarray, voter_token_seed: bytes) -> str:
        """Project 256-dim biometric via orthonormal transform and binarize -> irreversible 256-bit hex."""
        if len(biometric_vector) != self.dim:
            raise ValueError(f"Expected {self.dim} biometric features, got {len(biometric_vector)}")
        projected = self._orthogonal_transform(np.asarray(biometric_vector, dtype=np.float64), voter_token_seed)
        bits = (projected >= 0.0).astype(np.uint8)
        packed = np.packbits(bits)
        return packed.tobytes().hex()

    @staticmethod
    def hamming_similarity(hex_a: str, hex_b: str) -> float:
        """Compute normalized bit-level similarity in [0, 1] between two 256-bit BioHashes."""
        ba = bytes.fromhex(hex_a)
        bb = bytes.fromhex(hex_b)
        if len(ba) != len(bb):
            return 0.0
        diff_bits = sum((x ^ y).bit_count() for x, y in zip(ba, bb))
        total_bits = len(ba) * 8
        return 1.0 - (diff_bits / total_bits)

    def enroll_voter(self, voter_id: str, election_pq_keys: PQKeyPair) -> BiometricIdentity:
        """Enroll voter: compute irreversible BioHash & bind quantum-lattice Qenc."""
        token_seed = hashlib.sha256(f"TOKEN::{voter_id}".encode()).digest()
        raw = self.generate_raw_biometric(voter_id, noise_level=0.0)
        bh_hex = self.compute_biohash(raw, token_seed)
        salt = hashlib.sha256(f"SALT::{voter_id}".encode()).digest()[:16]
        commitment = hashlib.sha3_256(bytes.fromhex(bh_hex) + salt).hexdigest()

        # Bind BioHash into Quantum Lattice Identity Qenc
        _, ct = self.pq.kem_encapsulate(election_pq_keys.seed_hex, election_pq_keys.kem_pk)
        qenc_fp = hashlib.sha3_256(
            commitment.encode() + np.array(ct["u"][:32], dtype=np.int16).tobytes()
        ).hexdigest()[:32]

        return BiometricIdentity(
            voter_id=voter_id,
            enrolled_biohash_hex=bh_hex,
            salt_hex=salt.hex(),
            enrolled_commitment=commitment,
            qenc_fingerprint=qenc_fp,
            base_template=raw.tolist(),
        )

    def evaluate_temporal_trust(
        self,
        similarity: float,
        session_age_sec: float,
        device_anomaly_score: float = 0.0,
    ) -> float:
        """Compute temporal trust diffusion Td(t) in [0, 1] (Algorithm 3.1 Step 4)."""
        decay = math.exp(-max(0.0, session_age_sec) / 3600.0)
        td = (0.70 * similarity + 0.30 * decay) * max(0.0, 1.0 - device_anomaly_score)
        return round(min(1.0, max(0.0, td)), 4)

    def verify_voter(
        self,
        identity: BiometricIdentity,
        presented_bio_vector: np.ndarray,
        session_age_sec: float = 5.0,
        device_anomaly_score: float = 0.0,
    ) -> Dict[str, object]:
        """Authenticate voter via BioHash similarity and Td(t) without exposing raw template."""
        token_seed = hashlib.sha256(f"TOKEN::{identity.voter_id}".encode()).digest()
        live_bh = self.compute_biohash(presented_bio_vector, token_seed)
        similarity = self.hamming_similarity(identity.enrolled_biohash_hex, live_bh)
        td = self.evaluate_temporal_trust(similarity, session_age_sec, device_anomaly_score)
        authenticated = (similarity >= self.cfg.biohash_min_similarity) and (td >= 0.65)
        return {
            "authenticated": authenticated,
            "live_biohash": live_bh,
            "similarity": round(similarity, 4),
            "temporal_trust_td": td,
            "qenc_fingerprint": identity.qenc_fingerprint,
            "threshold": self.cfg.biohash_min_similarity,
        }
