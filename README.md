# CAF-IETS Quantum-Resistant Remote e-Voting Prototype

A working end-to-end prototype unifying the 5-layer architecture (**QR-DLI**, **SASCG**, **HVE-MASKD**, **ZKP-RTAL**, **FPTIO**) and 27-step **Algorithm 3.1 (CAF-IETS)** workflow.

## Implemented Components
- **QR-DLI & QLTBBV (`backend/crypto/lattice_pq.py`, `backend/crypto/biohash.py`)**: Ring-LWE Kyber-768 KEM & Dilithium-3 lattice signatures ($n=512, q=12289$) embedded from the Genesis Block, paired with 256-dim orthonormal **BioHash** enrollment and temporal trust $T_d(t)$.
- **SASCG (`backend/engine/governance.py`)**: Self-adaptive smart contract validating voter eligibility, preventing double-voting/replay via nullifiers, and auto-extending the voting window by `+6h` when turnout $p(t) < 65\%$ in the closing 3-hour window.
- **HVE-MASKD / NAHCVN (`backend/crypto/homomorphic.py`)**: 1024-bit Paillier additive homomorphic vote encryption with **4-of-7 Shamir Secret Sharing** across 7 independent Election Authorities.
- **BioHash DAG & ZKP-RTAL (`backend/engine/dag_ledger.py`, `backend/crypto/zkp.py`)**: Parallel DAG ledger (confirmation depth $\ge 6$) + real CDS94 Fiat-Shamir 1-of-$C$ Zero-Knowledge Proofs verified by 40 swarm agents on a parallel Audit Chain.
- **FPTIO / CAF-IETS (`backend/engine/federated_twin.py`)**: NumPy FedAvg federated threat model across 4 regions, 64-validator trust heatmap, causal risk forecasting, and automated bad-validator isolation.
- **Interactive UI (`frontend/`)**: React + Vite + Tailwind dashboard covering Architecture & Governance, Voter Booth, BioHash DAG & ZKP Audit Explorer, 4-of-7 Homomorphic Vault, and AI Twin Attack Lab & Literature Benchmarks.

## Running the Prototype

### 1. Run Verification Tests
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### 2. Start the Live Application
Double-click `run.bat` or run:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Then open **http://127.0.0.1:8000** in your browser.
