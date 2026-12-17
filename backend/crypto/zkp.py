"""ZKP-RTAL / ZKSCEF: Non-Interactive Zero-Knowledge 1-of-C Ballot Proof (CDS94).

Implements Slide 29 & Algorithm 3.1 Steps 15-17:
Proves in zero knowledge that an encrypted Paillier ciphertext c encrypts
one valid candidate weight M_j = B^j for j in {0, ..., C-1}, WITHOUT revealing
which candidate j was selected.

Protocol (Fiat-Shamir transformed Cramer-Damgard-Schoenmakers OR-proof):
For each candidate j:
  c_j = c * (1 + N)^(-B^j) mod N^2
  If j == chosen_index k, then c_k = r^N mod N^2 (an N-th residue).
  For j != k: simulate (e_j, z_j) with a_j = z_j^N * c_j^(-e_j) mod N^2.
  For j == k: pick random w, set a_k = w^N mod N^2.
  Compute global Fiat-Shamir challenge e = H(c, a_0, ..., a_{C-1}, context) mod 2^128.
  Set e_k = (e - sum_{j!=k} e_j) mod 2^128.
  Set z_k = w * r^(e_k) mod N^2 (actually mod N suffices, wait: z^N mod N^2 works directly with r in Z*_N!).
Verifier checks:
  1. sum(e_j) mod 2^128 == H(c, a_0, ..., a_{C-1}, context) mod 2^128
  2. For every j: z_j^N mod N^2 == a_j * c_j^(e_j) mod N^2
"""

from __future__ import annotations

import hashlib
import math
import secrets
from typing import Dict, List

from backend.crypto.homomorphic import CANDIDATE_PACK_BASE, PaillierPublicKey

CHALLENGE_MOD = 1 << 128


def _fiat_shamir_challenge(c: int, a_list: List[int], context: str) -> int:
    h = hashlib.sha3_256()
    h.update(str(c).encode())
    for a in a_list:
        h.update(b"|")
        h.update(str(a).encode())
    h.update(b"|")
    h.update(context.encode())
    return int.from_bytes(h.digest()[:16], "big")


class BallotZKPEngine:
    """Real Disjunctive Sigma Proof for 1-of-C Paillier Ballot Validity."""

    @staticmethod
    def _candidate_shifted_ciphertexts(
        c: int, num_candidates: int, pk: PaillierPublicKey
    ) -> List[int]:
        """Compute c_j = c * g^(-B^j) mod N^2 for each candidate j."""
        shifted: List[int] = []
        for j in range(num_candidates):
            mj = pow(CANDIDATE_PACK_BASE, j)
            # g^mj mod N^2 = (1 + mj * N) mod N^2; inverse is (1 - mj * N) mod N^2
            gm_inv = (1 - mj * pk.n) % pk.n2
            shifted.append((c * gm_inv) % pk.n2)
        return shifted

    def generate_proof(
        self,
        ciphertext: int,
        randomness_r: int,
        chosen_index: int,
        num_candidates: int,
        pk: PaillierPublicKey,
        context: str,
    ) -> Dict[str, object]:
        """Generate non-interactive ZKP pi_i proving ballot is valid 1-of-C without revealing choice."""
        shifted = self._candidate_shifted_ciphertexts(ciphertext, num_candidates, pk)

        a_list = [0] * num_candidates
        e_list = [0] * num_candidates
        z_list = [0] * num_candidates

        # Pick random w in Z*_N for the real branch chosen_index
        w = secrets.randbelow(pk.n - 2) + 2
        while math.gcd(w, pk.n) != 1:
            w = secrets.randbelow(pk.n - 2) + 2
        a_list[chosen_index] = pow(w, pk.n, pk.n2)

        # Simulate all non-chosen branches j != chosen_index
        sim_sum = 0
        for j in range(num_candidates):
            if j == chosen_index:
                continue
            ej = secrets.randbelow(CHALLENGE_MOD)
            zj = secrets.randbelow(pk.n - 2) + 2
            while math.gcd(zj, pk.n) != 1:
                zj = secrets.randbelow(pk.n - 2) + 2
            # a_j = z_j^N * (c_j^(-e_j)) mod N^2
            cj_inv = pow(shifted[j], -1, pk.n2)
            aj = (pow(zj, pk.n, pk.n2) * pow(cj_inv, ej, pk.n2)) % pk.n2
            e_list[j] = ej
            z_list[j] = zj
            a_list[j] = aj
            sim_sum = (sim_sum + ej) % CHALLENGE_MOD

        # Global Fiat-Shamir challenge
        e_total = _fiat_shamir_challenge(ciphertext, a_list, context)
        e_real = (e_total - sim_sum) % CHALLENGE_MOD
        e_list[chosen_index] = e_real

        # Real response: z_k = w * r^(e_k) mod N^2 (note (r^e_k)^N = (r^N)^e_k = c_k^e_k mod N^2)
        z_real = (w * pow(randomness_r, e_real, pk.n2)) % pk.n2
        z_list[chosen_index] = z_real

        proof_hash = hashlib.sha3_256(
            "|".join(str(x) for x in a_list + e_list).encode()
        ).hexdigest()

        return {
            "scheme": "CDS94-FiatShamir-Paillier-OR",
            "num_candidates": num_candidates,
            "context": context,
            "a": [hex(x) for x in a_list],
            "e": [hex(x) for x in e_list],
            "z": [hex(x) for x in z_list],
            "proof_digest": proof_hash,
        }

    def verify_proof(
        self,
        ciphertext: int,
        proof: Dict[str, object],
        pk: PaillierPublicKey,
    ) -> bool:
        """Verify 1-of-C ZKP without knowing which candidate was selected."""
        try:
            num_candidates = int(proof["num_candidates"])  # type: ignore[arg-type]
            context = str(proof["context"])
            a_list = [int(x, 16) for x in proof["a"]]  # type: ignore[attr-defined]
            e_list = [int(x, 16) for x in proof["e"]]  # type: ignore[attr-defined]
            z_list = [int(x, 16) for x in proof["z"]]  # type: ignore[attr-defined]

            if not (len(a_list) == len(e_list) == len(z_list) == num_candidates):
                return False

            # Check challenge sum
            expected_e = _fiat_shamir_challenge(ciphertext, a_list, context)
            if (sum(e_list) % CHALLENGE_MOD) != expected_e:
                return False

            # Check each branch j: z_j^N == a_j * c_j^(e_j) mod N^2
            shifted = self._candidate_shifted_ciphertexts(ciphertext, num_candidates, pk)
            for j in range(num_candidates):
                lhs = pow(z_list[j], pk.n, pk.n2)
                rhs = (a_list[j] * pow(shifted[j], e_list[j], pk.n2)) % pk.n2
                if lhs != rhs:
                    return False
            return True
        except Exception:
            return False
