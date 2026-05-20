from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Verdict:
    perspective: str  # "budget" | "values" | "feasibility"
    signal: str       # "PASS" | "FLAG" | "KILL"
    reason: str


@dataclass
class IdeaResult:
    idea_id: str
    text: str
    verdicts: list[Verdict] = field(default_factory=list)
    score: int = 0  # PASS=2, FLAG=1, KILL=0

    def compute_score(self) -> None:
        weights = {"PASS": 2, "FLAG": 1, "KILL": 0}
        self.score = sum(weights.get(v.signal, 0) for v in self.verdicts)


@dataclass
class RouteSignal:
    action: str                        # "advance" | "regenerate" | "surface_best" | "reject_input"
    directive: Optional[str] = None    # message back to Generator if regenerating
    winner: Optional[IdeaResult] = None  # set when action == "advance" or "surface_best"


@dataclass
class CouncilSession:
    session_id: str
    theme: str
    rounds: list = field(default_factory=list)
    token_budget: int = 50_000
    tokens_used: int = 0
    final_pitch: Optional[str] = None
