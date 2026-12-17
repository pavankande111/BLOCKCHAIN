"""QR-DLI Genesis Block, BioHash DAG (BDIEIM), and Parallel Audit Chain (ZKP-RTAL)."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

from backend.config import CryptoConfig
from backend.crypto.lattice_pq import LatticePQEngine, PQKeyPair


@dataclass
class DAGVertex:
    vertex_id: str
    index: int
    vertex_type: str  # "GENESIS", "BALLOT", "INTERVENTION"
    parents: List[str]
    encrypted_ballot_hash: str
    biohash_hex: str
    qenc_fingerprint: str
    nullifier: str
    pq_signature_digest: str
    audit_proof_id: Optional[str]
    timestamp: float
    validation_state: str  # "CONFIRMED", "FINALIZED"
    confirmation_depth: int = 0
    payload_preview: Dict[str, object] = field(default_factory=dict)


@dataclass
class AuditRecord:
    proof_id: str
    vertex_id: str
    ballot_ciphertext_hex: str
    zkp_proof: Dict[str, object]
    verified_by_swarm: bool
    swarm_approvals: int
    swarm_total: int
    timestamp: float


class BioHashDAGLedger:
    """Quantum-Resistant Genesis Block + Parallel DAG + Real-Time ZKP Audit Chain."""

    def __init__(self, cfg: CryptoConfig, pq: LatticePQEngine, election_id: str, pq_keys: PQKeyPair):
        self.cfg = cfg
        self.pq = pq
        self.election_id = election_id
        self.pq_keys = pq_keys
        self.vertices: List[DAGVertex] = []
        self.vertex_map: Dict[str, DAGVertex] = {}
        self.tips: List[str] = []
        self.audit_chain: List[AuditRecord] = []
        self.audit_map: Dict[str, AuditRecord] = {}
        self.ciphertexts: List[int] = []  # Encrypted ballots stored for homomorphic tally

        self._create_genesis_block()

    def _create_genesis_block(self) -> None:
        now = time.time()
        genesis_payload = {
            "election_id": self.election_id,
            "kem_alg": "Kyber-768-RingLWE",
            "sig_alg": "Dilithium-3-Lattice",
            "n": self.cfg.lattice_dimension,
            "q": self.cfg.modulus_prime,
            "timestamp": now,
        }
        msg = json.dumps(genesis_payload, sort_keys=True).encode()
        sig = self.pq.sign(self.pq_keys, msg)
        sig_digest = hashlib.sha3_256(str(sig["c_hash"]).encode()).hexdigest()[:32]
        genesis_id = "GENESIS-" + hashlib.sha3_256(msg).hexdigest()[:14].upper()

        vertex = DAGVertex(
            vertex_id=genesis_id,
            index=0,
            vertex_type="GENESIS",
            parents=[],
            encrypted_ballot_hash="0" * 64,
            biohash_hex="0" * 64,
            qenc_fingerprint=self.pq_keys.public_summary()["kem_pk_fingerprint"],  # type: ignore[arg-type]
            nullifier="GENESIS_ROOT",
            pq_signature_digest=sig_digest,
            audit_proof_id=None,
            timestamp=now,
            validation_state="FINALIZED",
            confirmation_depth=self.cfg.dag_confirmation_depth,
            payload_preview=genesis_payload,
        )
        self.vertices.append(vertex)
        self.vertex_map[genesis_id] = vertex
        self.tips = [genesis_id]

    def _select_parents(self, fan_in: int = 2) -> List[str]:
        if not self.tips:
            return [self.vertices[0].vertex_id]
        selected = self.tips[-fan_in:]
        return list(dict.fromkeys(selected))

    def _propagate_confirmations(self, new_vertex_id: str) -> None:
        """Increment confirmation depth along ancestor links; finalize at depth >= 6."""
        visited = set()
        queue = list(self.vertex_map[new_vertex_id].parents)
        depth = 1
        while queue and depth <= 10:
            next_q: List[str] = []
            for pid in queue:
                if pid in visited or pid not in self.vertex_map:
                    continue
                visited.add(pid)
                v = self.vertex_map[pid]
                v.confirmation_depth = max(v.confirmation_depth, depth)
                if v.confirmation_depth >= self.cfg.dag_confirmation_depth:
                    v.validation_state = "FINALIZED"
                next_q.extend(v.parents)
            queue = next_q
            depth += 1

    def add_ballot_vertex(
        self,
        ciphertext_int: int,
        biohash_hex: str,
        qenc_fingerprint: str,
        nullifier: str,
        zkp_proof: Dict[str, object],
        swarm_approvals: int,
        swarm_total: int,
        parallel_width: int = 2,
    ) -> Dict[str, object]:
        """Append encrypted ballot to DAG and ZKP proof to parallel Audit Chain."""
        now = time.time()
        parents = self._select_parents(fan_in=parallel_width)
        ct_bytes = str(ciphertext_int).encode()
        ballot_hash = hashlib.sha3_256(ct_bytes).hexdigest()

        vertex_body = f"{self.election_id}|{parents}|{ballot_hash}|{biohash_hex}|{nullifier}|{now}"
        pq_sig = self.pq.sign(self.pq_keys, vertex_body.encode())
        pq_valid = self.pq.verify(
            self.pq_keys.seed_hex, self.pq_keys.sig_pk, vertex_body.encode(), pq_sig
        )
        sig_digest = hashlib.sha3_256(str(pq_sig["c_hash"]).encode()).hexdigest()[:32]

        idx = len(self.vertices)
        vertex_id = f"DAG-{idx:04d}-" + hashlib.sha3_256(vertex_body.encode()).hexdigest()[:8].upper()
        proof_id = f"ZKP-{idx:04d}-" + str(zkp_proof["proof_digest"])[:8].upper()

        vertex = DAGVertex(
            vertex_id=vertex_id,
            index=idx,
            vertex_type="BALLOT",
            parents=parents,
            encrypted_ballot_hash=ballot_hash,
            biohash_hex=biohash_hex,
            qenc_fingerprint=qenc_fingerprint,
            nullifier=nullifier,
            pq_signature_digest=sig_digest,
            audit_proof_id=proof_id,
            timestamp=now,
            validation_state="CONFIRMED",
            confirmation_depth=1,
            payload_preview={"pq_signature_valid": pq_valid, "parents_count": len(parents)},
        )
        self.vertices.append(vertex)
        self.vertex_map[vertex_id] = vertex
        self.ciphertexts.append(ciphertext_int)

        # Update DAG tips (keep active parallel frontier up to 4 tips)
        for p in parents:
            if p in self.tips and len(self.tips) > 2:
                self.tips.remove(p)
        self.tips.append(vertex_id)
        if len(self.tips) > 4:
            self.tips = self.tips[-4:]

        self._propagate_confirmations(vertex_id)

        audit = AuditRecord(
            proof_id=proof_id,
            vertex_id=vertex_id,
            ballot_ciphertext_hex=hex(ciphertext_int),
            zkp_proof=zkp_proof,
            verified_by_swarm=True,
            swarm_approvals=swarm_approvals,
            swarm_total=swarm_total,
            timestamp=now,
        )
        self.audit_chain.append(audit)
        self.audit_map[proof_id] = audit

        return {
            "vertex_id": vertex_id,
            "proof_id": proof_id,
            "parents": parents,
            "ballot_hash": ballot_hash,
            "pq_signature_digest": sig_digest,
            "pq_signature_valid": pq_valid,
            "confirmation_depth": vertex.confirmation_depth,
            "validation_state": vertex.validation_state,
        }

    def record_intervention(self, reason: str, isolated_validators: List[str], risk_score: float) -> str:
        """Record CAF-IETS causal security intervention directly onto immutable DAG."""
        now = time.time()
        parents = self._select_parents(fan_in=2)
        body = json.dumps(
            {"type": "INTERVENTION", "reason": reason, "isolated": isolated_validators, "risk": risk_score, "t": now},
            sort_keys=True,
        )
        sig = self.pq.sign(self.pq_keys, body.encode())
        sig_digest = hashlib.sha3_256(str(sig["c_hash"]).encode()).hexdigest()[:32]
        idx = len(self.vertices)
        vertex_id = f"ALERT-{idx:04d}-" + hashlib.sha3_256(body.encode()).hexdigest()[:6].upper()

        vertex = DAGVertex(
            vertex_id=vertex_id,
            index=idx,
            vertex_type="INTERVENTION",
            parents=parents,
            encrypted_ballot_hash=hashlib.sha3_256(body.encode()).hexdigest(),
            biohash_hex="SYSTEM_CAUSAL_TWIN",
            qenc_fingerprint="CAF-IETS",
            nullifier=f"INT_{idx}",
            pq_signature_digest=sig_digest,
            audit_proof_id=None,
            timestamp=now,
            validation_state="FINALIZED",
            confirmation_depth=self.cfg.dag_confirmation_depth,
            payload_preview={
                "reason": reason,
                "isolated_validators": isolated_validators,
                "risk_score": round(risk_score, 4),
            },
        )
        self.vertices.append(vertex)
        self.vertex_map[vertex_id] = vertex
        self.tips.append(vertex_id)
        if len(self.tips) > 4:
            self.tips = self.tips[-4:]
        self._propagate_confirmations(vertex_id)
        return vertex_id

    def get_snapshot(self, limit: int = 60) -> Dict[str, object]:
        recent = self.vertices[-limit:]
        ballot_count = sum(1 for v in self.vertices if v.vertex_type == "BALLOT")
        finalized_count = sum(1 for v in self.vertices if v.validation_state == "FINALIZED")
        interventions = sum(1 for v in self.vertices if v.vertex_type == "INTERVENTION")
        return {
            "genesis_id": self.vertices[0].vertex_id,
            "total_vertices": len(self.vertices),
            "ballot_vertices": ballot_count,
            "finalized_vertices": finalized_count,
            "intervention_vertices": interventions,
            "active_tips": list(self.tips),
            "audit_records_count": len(self.audit_chain),
            "vertices": [
                {
                    "vertex_id": v.vertex_id,
                    "index": v.index,
                    "vertex_type": v.vertex_type,
                    "parents": v.parents,
                    "encrypted_ballot_hash": v.encrypted_ballot_hash[:20] + "...",
                    "biohash_preview": v.biohash_hex[:16] + "...",
                    "qenc_fingerprint": v.qenc_fingerprint,
                    "pq_signature_digest": v.pq_signature_digest,
                    "audit_proof_id": v.audit_proof_id,
                    "confirmation_depth": v.confirmation_depth,
                    "validation_state": v.validation_state,
                    "timestamp": v.timestamp,
                    "payload_preview": v.payload_preview,
                }
                for v in recent
            ],
        }
