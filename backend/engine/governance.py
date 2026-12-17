"""SASCG: Self-Adaptive Smart Contract Governance Engine.

Implements Slide 27 & Algorithm 3.1 eligibility/window checks:
- Dynamic turnout monitoring p(t) vs 65% threshold
- Automatic +6h voting window extension without human intervention
- Nullifier registry preventing double voting and replay attacks
- Structural ballot validation
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Dict, List, Set

from backend.config import CryptoConfig
from backend.crypto.biohash import BiometricIdentity


@dataclass
class GovernanceEvent:
    timestamp: float
    event_type: str
    message: str
    turnout_pct: float
    window_hours: int


class AdaptiveGovernanceEngine:
    """Self-Adaptive Smart Contract for Eligibility, Anti-Replay, and Window Adaptation."""

    def __init__(self, cfg: CryptoConfig, total_registered: int, candidates: List[str]):
        self.cfg = cfg
        self.total_registered = total_registered
        self.candidates = candidates
        self.registered_voters: Dict[str, BiometricIdentity] = {}
        self.spent_nullifiers: Set[str] = set()
        self.voted_voter_ids: Set[str] = set()

        self.start_time = time.time()
        self.window_hours = 12
        self.elapsed_simulated_hours = 2.0
        self.extensions_applied = 0
        self.status = "ACTIVE"  # ACTIVE, EXTENDED, CLOSED
        self.events: List[GovernanceEvent] = []

        self._log_event("CONTRACT_DEPLOYED", f"SASCG deployed with 65% turnout rule & {len(candidates)} candidates.")

    def _log_event(self, event_type: str, message: str) -> None:
        self.events.append(
            GovernanceEvent(
                timestamp=time.time(),
                event_type=event_type,
                message=message,
                turnout_pct=self.turnout_pct(),
                window_hours=self.window_hours,
            )
        )

    def register_voter(self, identity: BiometricIdentity) -> None:
        self.registered_voters[identity.voter_id] = identity

    def turnout_ratio(self) -> float:
        denom = max(1, len(self.registered_voters) or self.total_registered)
        return len(self.voted_voter_ids) / denom

    def turnout_pct(self) -> float:
        return round(self.turnout_ratio() * 100.0, 2)

    @staticmethod
    def compute_nullifier(voter_id: str, biohash_hex: str, election_id: str) -> str:
        return hashlib.sha3_256(f"NULLIFIER|{election_id}|{voter_id}|{biohash_hex}".encode()).hexdigest()

    def validate_eligibility_and_ballot(
        self,
        voter_id: str,
        candidate_index: int,
        nullifier: str,
    ) -> Dict[str, object]:
        """Inline contract validation: registration, window status, double-vote/replay, candidate bounds."""
        if self.status == "CLOSED":
            return {"valid": False, "reason": "VOTING_WINDOW_CLOSED"}
        if voter_id not in self.registered_voters:
            return {"valid": False, "reason": "UNREGISTERED_VOTER"}
        if candidate_index < 0 or candidate_index >= len(self.candidates):
            return {"valid": False, "reason": "INVALID_BALLOT_STRUCTURE"}
        if nullifier in self.spent_nullifiers or voter_id in self.voted_voter_ids:
            return {"valid": False, "reason": "REPLAY_OR_DOUBLE_VOTE_DETECTED"}
        return {"valid": True, "reason": "ELIGIBLE"}

    def commit_vote(self, voter_id: str, nullifier: str) -> None:
        self.spent_nullifiers.add(nullifier)
        self.voted_voter_ids.add(voter_id)

    def evaluate_window_adaptation(self, advance_hours: float = 0.0) -> Dict[str, object]:
        """Slide 27 rule: If p(t) < 65% in sliding closing 3-hour window, auto-extend +6h."""
        self.elapsed_simulated_hours += advance_hours
        remaining = self.window_hours - self.elapsed_simulated_hours
        p_t = self.turnout_ratio()

        triggered = False
        if remaining <= 3.0 and p_t < self.cfg.sascg_turnout_threshold and self.extensions_applied < 2:
            self.window_hours += self.cfg.sascg_extension_hours
            self.extensions_applied += 1
            self.status = "EXTENDED"
            triggered = True
            self._log_event(
                "AUTO_WINDOW_EXTENSION",
                f"Turnout p(t)={p_t*100:.1f}% < 65% within closing 3h window -> extended +{self.cfg.sascg_extension_hours}h (total {self.window_hours}h).",
            )
        elif self.elapsed_simulated_hours >= self.window_hours:
            self.status = "CLOSED"
            self._log_event("ELECTION_CLOSED", "Voting window concluded via autonomous smart contract.")

        return {
            "status": self.status,
            "turnout_pct": self.turnout_pct(),
            "threshold_pct": round(self.cfg.sascg_turnout_threshold * 100, 1),
            "elapsed_hours": round(self.elapsed_simulated_hours, 2),
            "window_hours": self.window_hours,
            "remaining_hours": round(max(0.0, self.window_hours - self.elapsed_simulated_hours), 2),
            "extensions_applied": self.extensions_applied,
            "extension_triggered_now": triggered,
        }

    def close_election(self) -> None:
        self.status = "CLOSED"
        self._log_event("ELECTION_CLOSED", "Election closed for final multi-authority homomorphic tally.")

    def reopen_if_needed(self) -> None:
        if self.status == "CLOSED":
            self.status = "EXTENDED" if self.extensions_applied > 0 else "ACTIVE"

    def get_state(self) -> Dict[str, object]:
        return {
            "status": self.status,
            "registered_voters": len(self.registered_voters),
            "votes_cast": len(self.voted_voter_ids),
            "turnout_pct": self.turnout_pct(),
            "threshold_pct": round(self.cfg.sascg_turnout_threshold * 100, 1),
            "elapsed_hours": round(self.elapsed_simulated_hours, 2),
            "window_hours": self.window_hours,
            "remaining_hours": round(max(0.0, self.window_hours - self.elapsed_simulated_hours), 2),
            "extensions_applied": self.extensions_applied,
            "events": [
                {
                    "timestamp": e.timestamp,
                    "event_type": e.event_type,
                    "message": e.message,
                    "turnout_pct": e.turnout_pct,
                    "window_hours": e.window_hours,
                }
                for e in self.events[-15:]
            ],
        }
