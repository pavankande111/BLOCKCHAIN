"""Configuration, hyperparameters (Slide 32), and benchmark/scenario presets."""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class CryptoConfig:
    # Slide 32: Cryptographic & System Hyperparameter Specifications
    lattice_dimension: int = 512        # n = 512
    modulus_prime: int = 12289          # q = 12289
    biometric_feature_size: int = 256   # 256 features for BioHash
    ballot_key_length: int = 256        # 256 bits symmetric/KEM secret
    homomorphic_batch_size: int = 1024  # NAHCVN batch size
    dag_confirmation_depth: int = 6     # 6 vertices finality threshold
    validator_pool_size: int = 64       # 64 validator nodes
    swarm_agent_count: int = 40         # 40 ZKSCEF swarm agents
    causal_twin_window_min: int = 30    # 30 minutes look-ahead window
    authority_total_shards: int = 7     # m = 7 independent authorities
    authority_quorum: int = 4           # t = 4 quorum required
    paillier_bits: int = 1024           # 1024-bit modulus (512-bit primes p, q)
    sascg_turnout_threshold: float = 0.65  # 65% participation threshold
    sascg_extension_hours: int = 6      # +6h automatic extension
    biohash_min_similarity: float = 0.78   # Threshold for biometric acceptance


@dataclass(frozen=True)
class ElectionScenarioPreset:
    id: str
    name: str
    description: str
    registered_voters: int
    network_drop_rate: float
    base_latency_ms: float
    adversarial_rate: float
    candidates: List[str] = field(default_factory=list)


SCENARIO_PRESETS: Dict[str, ElectionScenarioPreset] = {
    "urban_municipal": ElectionScenarioPreset(
        id="urban_municipal",
        name="Urban Municipal Election",
        description="High concurrency spikes, dense connectivity, rapid transaction rates (50k scale profile).",
        registered_voters=50,
        network_drop_rate=0.01,
        base_latency_ms=18.0,
        adversarial_rate=0.02,
        candidates=["Aarav Mehta (Civic Progress)", "Priya Nair (Metro Future)", "Rohan Deshmukh (Green Urban)", "Meera Joshi (Independent)"],
    ),
    "rural_panchayat": ElectionScenarioPreset(
        id="rural_panchayat",
        name="Rural Panchayat Voting",
        description="Intermittent low-bandwidth connections, frequent network drops, testing DAG propagation & SASCG extension.",
        registered_voters=30,
        network_drop_rate=0.18,
        base_latency_ms=95.0,
        adversarial_rate=0.03,
        candidates=["Suresh Patil (Gram Vikas)", "Kavita Shinde (Kisan Ekta)", "Dinesh Kulkarni (Samaj Seva)"],
    ),
    "overseas_remote": ElectionScenarioPreset(
        id="overseas_remote",
        name="University & Overseas Remote",
        description="Heterogeneous mobile/desktop access across global IPs with strict biometric & PQ verification.",
        registered_voters=40,
        network_drop_rate=0.05,
        base_latency_ms=62.0,
        adversarial_rate=0.04,
        candidates=["Ananya Verma (Global Scholars)", "Kabir Rao (Digital Campus)", "Neha Iyer (Open Access)"],
    ),
    "high_risk": ElectionScenarioPreset(
        id="high_risk",
        name="High-Risk Adversarial Constituency",
        description="Active adversarial injections: replay attempts, ballot tampering, and colluding malicious validators.",
        registered_voters=35,
        network_drop_rate=0.04,
        base_latency_ms=34.0,
        adversarial_rate=0.28,
        candidates=["Vikram Sen (Integrity Front)", "Divya Menon (Secure Future)", "Arjun Kapoor (Reform Alliance)"],
    ),
}


# Literature baselines from Slides 37-42 for side-by-side comparison
LITERATURE_BASELINES = [
    {
        "name": "Blockchain [3]",
        "auth_accuracy": 91.8,
        "tally_reliability": 89.6,
        "fraud_precision": 88.9,
        "latency_s": 1.92,
        "ledger_integrity": 94.1,
        "risk_forecast": 84.8,
        "quantum_safe": False,
        "real_time_zkp": False,
    },
    {
        "name": "Transformer [8]",
        "auth_accuracy": 93.4,
        "tally_reliability": 91.8,
        "fraud_precision": 91.4,
        "latency_s": 1.61,
        "ledger_integrity": 95.7,
        "risk_forecast": 88.5,
        "quantum_safe": False,
        "real_time_zkp": False,
    },
    {
        "name": "Organizational [23]",
        "auth_accuracy": 94.2,
        "tally_reliability": 92.4,
        "fraud_precision": 92.0,
        "latency_s": 1.48,
        "ledger_integrity": 96.4,
        "risk_forecast": 89.2,
        "quantum_safe": False,
        "real_time_zkp": False,
    },
    {
        "name": "Game Model [25]",
        "auth_accuracy": 92.6,
        "tally_reliability": 90.5,
        "fraud_precision": 90.1,
        "latency_s": 1.72,
        "ledger_integrity": 95.0,
        "risk_forecast": 87.1,
        "quantum_safe": False,
        "real_time_zkp": False,
    },
]
