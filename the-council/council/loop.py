import json
import uuid
from datetime import datetime
from pathlib import Path

from .agents.coordinator import CoordinatorAgent, BudgetExceeded
from .agents.councillor import CouncillorAgent
from .agents.generator import GeneratorAgent
from .agents.pitch_writer import PitchWriterAgent
from .models import CouncilSession, IdeaResult
from . import trace

# ── QUESTION 4: Where does the system enforce max 2 rounds? Is that the model's decision or the code's?
#    (Add your answer as a comment below this line)
_MAX_ROUNDS = 2
_TOKEN_BUDGET = 50_000
_SESSIONS_DIR = Path(__file__).parent.parent / "sessions"


def run(theme: str) -> CouncilSession:
    session = CouncilSession(
        session_id=str(uuid.uuid4())[:8],
        theme=theme,
        token_budget=_TOKEN_BUDGET,
    )

    coordinator = CoordinatorAgent()
    generator = GeneratorAgent()
    councillor = CouncillorAgent()
    pitch_writer = PitchWriterAgent()

    # Validate input
    route_signal, tokens = coordinator.validate_input(theme)
    session.tokens_used += tokens

    if route_signal.action == "reject_input":
        trace.show_rejection(route_signal.directive or "Invalid input.")
        return session

    directive: str | None = None

    # ── QUESTION 3: The Councillor doesn't know what round it's in. Find where round state lives. Who owns it?
    #    (Add your answer as a comment below this line)
    for round_number in range(1, _MAX_ROUNDS + 1):
        trace.show_round_start(round_number, theme)
        round_tokens = 0

        # Budget check before generator
        try:
            coordinator.check_token_budget(session.tokens_used, session.token_budget)
        except BudgetExceeded as e:
            trace.show_no_winner()
            break

        # Generate ideas
        # ── QUESTION 5: What would change if all agents shared a single session object instead of receiving explicit inputs?
        #    What would you gain? What would you lose?
        #    (Add your answer as a comment below this line)
        ideas, gen_tokens = generator.generate(theme, directive)
        round_tokens += gen_tokens
        session.tokens_used += gen_tokens
        trace.show_ideas(ideas)

        # Budget check before councillor
        try:
            coordinator.check_token_budget(session.tokens_used, session.token_budget)
        except BudgetExceeded as e:
            trace.show_no_winner()
            break

        # Evaluate ideas
        # ── QUESTION 2: What does stop_reason tell you? What happens if you ignore it?
        #    (Hint: look at base.py _call() — is stop_reason checked before this line uses the response?)
        #    (Add your answer as a comment below this line)
        try:
            # ── QUESTION 1: Where does the Councillor receive its input? Where does that input come from?
            #    (Add your answer as a comment below this line)
            results, council_tokens = councillor.evaluate(ideas)
        except (ValueError, Exception) as e:
            trace.console.print(f"[red]Councillor error: {e}[/red]")
            break

        round_tokens += council_tokens
        session.tokens_used += council_tokens
        trace.show_verdicts(results)

        # Parse and aggregate
        results = coordinator.parse_councillor_output(results)

        # Route
        signal, route_tokens = coordinator.route(results, round_number, _MAX_ROUNDS)
        round_tokens += route_tokens
        session.tokens_used += route_tokens
        trace.show_round_summary(round_number, signal, round_tokens, results)

        round_record = {
            "round": round_number,
            "ideas": ideas,
            "results": [
                {
                    "idea_id": r.idea_id,
                    "score": r.score,
                    "verdicts": [{"perspective": v.perspective, "signal": v.signal, "reason": v.reason} for v in r.verdicts],
                }
                for r in results
            ],
            "routing": signal.action,
            "tokens": round_tokens,
        }
        session.rounds.append(round_record)

        if signal.action in ("advance", "surface_best") and signal.winner:
            # Budget check before pitch writer
            try:
                coordinator.check_token_budget(session.tokens_used, session.token_budget)
            except BudgetExceeded:
                trace.show_no_winner()
                break

            pitch, pitch_tokens = pitch_writer.write_pitch(signal.winner)
            session.tokens_used += pitch_tokens
            session.final_pitch = pitch
            trace.show_pitch(pitch, signal.winner)
            break

        elif signal.action == "regenerate":
            directive = signal.directive

    else:
        trace.show_no_winner()

    trace.show_session_total(session.tokens_used, session.token_budget)
    _save_session(session)
    return session


def _save_session(session: CouncilSession) -> None:
    _SESSIONS_DIR.mkdir(exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = _SESSIONS_DIR / f"session_{timestamp}_{session.session_id}.json"
    data = {
        "session_id": session.session_id,
        "theme": session.theme,
        "rounds": session.rounds,
        "tokens_used": session.tokens_used,
        "token_budget": session.token_budget,
        "final_pitch": session.final_pitch,
    }
    path.write_text(json.dumps(data, indent=2))
