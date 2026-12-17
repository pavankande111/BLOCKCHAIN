"""FastAPI Server for the Unified CAF-IETS / 5-Layer Quantum-Resistant e-Voting Prototype."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.config import SCENARIO_PRESETS
from backend.engine.orchestrator import ElectionOrchestrator

app = FastAPI(
    title="CAF-IETS Quantum-Resistant Remote e-Voting Prototype",
    version="1.0.0",
    description="5-Layer Post-Quantum, Homomorphic, ZKP-DAG & Federated Causal AI Voting System",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active singleton election state (seeded with initial votes so dashboard is rich immediately)
_SYSTEM = ElectionOrchestrator("urban_municipal")
_SYSTEM.simulate_traffic(8)


class ScenarioSwitchRequest(BaseModel):
    scenario_id: str
    seed_votes: int = Field(default=6, ge=0, le=30)


class RegisterVoterRequest(BaseModel):
    voter_id: str


class CastVoteRequest(BaseModel):
    voter_id: str
    candidate_index: int
    biometric_noise: float = Field(default=0.05, ge=0.0, le=2.0)
    simulate_impostor: bool = False
    simulate_replay: bool = False
    simulate_tamper_zkp: bool = False


class SimulateTrafficRequest(BaseModel):
    count: int = Field(default=8, ge=1, le=50)


class TallyRequest(BaseModel):
    authority_ids: List[int]


class AdvanceTimeRequest(BaseModel):
    hours: float = Field(default=8.0, ge=0.5, le=24.0)


class AttackRequest(BaseModel):
    attack_type: str


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "election_id": _SYSTEM.election_id}


@app.get("/api/dashboard")
def get_dashboard() -> dict:
    return _SYSTEM.get_full_dashboard()


@app.post("/api/scenario")
def switch_scenario(req: ScenarioSwitchRequest) -> dict:
    global _SYSTEM
    if req.scenario_id not in SCENARIO_PRESETS:
        raise HTTPException(status_code=400, detail=f"Unknown scenario: {req.scenario_id}")
    _SYSTEM = ElectionOrchestrator(req.scenario_id)
    if req.seed_votes > 0:
        _SYSTEM.simulate_traffic(req.seed_votes)
    return _SYSTEM.get_full_dashboard()


@app.post("/api/voters/register")
def register_voter(req: RegisterVoterRequest) -> dict:
    if not req.voter_id.strip():
        raise HTTPException(status_code=400, detail="Voter ID cannot be empty")
    return _SYSTEM.register_custom_voter(req.voter_id)


@app.post("/api/vote")
def cast_vote(req: CastVoteRequest) -> dict:
    return _SYSTEM.cast_vote(
        voter_id=req.voter_id,
        candidate_index=req.candidate_index,
        biometric_noise=req.biometric_noise,
        simulate_impostor=req.simulate_impostor,
        simulate_replay=req.simulate_replay,
        simulate_tamper_zkp=req.simulate_tamper_zkp,
    )


@app.post("/api/simulate")
def simulate_traffic(req: SimulateTrafficRequest) -> dict:
    return _SYSTEM.simulate_traffic(req.count)


@app.get("/api/audit/{proof_id}")
def verify_audit(proof_id: str) -> dict:
    res = _SYSTEM.verify_audit_proof(proof_id)
    if not res.get("found"):
        raise HTTPException(status_code=404, detail="Audit proof ID not found")
    return res


@app.post("/api/tally")
def tally_election(req: TallyRequest) -> dict:
    return _SYSTEM.tally_votes(req.authority_ids)


@app.post("/api/governance/advance")
def advance_governance_window(req: AdvanceTimeRequest) -> dict:
    return _SYSTEM.governance.evaluate_window_adaptation(advance_hours=req.hours)


@app.post("/api/attack")
def inject_attack(req: AttackRequest) -> dict:
    return _SYSTEM.inject_attack(req.attack_type)


# Serve built React frontend if present
FRONTEND_DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        candidate = FRONTEND_DIST / full_path
        if candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
