import json
from .base import BaseAgent
from ..models import IdeaResult, RouteSignal

_MAX_SCORE = 6  # 3 perspectives × PASS(2) = 6
_PASS_THRESHOLD = 4  # majority PASS = at least 2 PASS verdicts out of 3


class BudgetExceeded(Exception):
    pass


class CoordinatorAgent(BaseAgent):

    def validate_input(self, theme: str) -> tuple[RouteSignal, int]:
        system_prompt = ""
        # TODO (fill in): Write the prompt that asks the model to decide if the theme is a valid product idea space. Should return JSON: {valid: bool, reason: str}.
        raw, tokens = self._call(
            prompt=f"Theme: {theme}",
            system_prompt=system_prompt,
            response_mime_type="application/json",
        )
        data = json.loads(raw)
        if not data.get("valid", False):
            return RouteSignal(action="reject_input", directive=data.get("reason", "Invalid input.")), tokens
        return RouteSignal(action="advance"), tokens

    def aggregate_verdicts(self, results: list[IdeaResult]) -> dict[str, str]:
        """Pre-built reference: hardcoded majority-rules aggregation. The model-based
        version in route() supersedes this, but it's useful for understanding the logic."""
        summary = {}
        for result in results:
            kills = sum(1 for v in result.verdicts if v.signal == "KILL")
            passes = sum(1 for v in result.verdicts if v.signal == "PASS")
            if kills >= 2:
                summary[result.idea_id] = "KILLED"
            elif passes >= 2:
                summary[result.idea_id] = "PASS"
            else:
                summary[result.idea_id] = "FLAG"
        return summary

    def parse_councillor_output(self, results: list[IdeaResult]) -> list[IdeaResult]:
        """Cleans Councillor verdicts — strips any invalid signal values before routing."""
        parsed = []
        for result in results:
            if not result.verdicts:
                continue
            valid_signals = {"PASS", "FLAG", "KILL"}
            clean_verdicts = [v for v in result.verdicts if v.signal in valid_signals]
            if not clean_verdicts:
                continue
            result.verdicts = clean_verdicts
            result.compute_score()
            parsed.append(result)
        return parsed

    def route(
        self,
        results: list[IdeaResult],
        round_number: int,
        max_rounds: int,
    ) -> tuple[RouteSignal, int]:
        verdict_lines = []
        for result in results:
            verdict_lines.append(f"\n{result.idea_id}: {result.text}")
            for v in result.verdicts:
                verdict_lines.append(f"  {v.perspective}: {v.signal} — {v.reason}")

        user_msg = (
            f"Round {round_number} of {max_rounds}. "
            f"Final round: {'YES — surface best survivor if nothing clearly passes.' if round_number >= max_rounds else 'No.'}\n"
            f"\nCouncil verdicts:\n{''.join(verdict_lines)}\n\n"
            f'Return JSON: {{"action": "advance"|"regenerate"|"surface_best", '
            f'"winner_idea_id": "idea_1"|"idea_2"|null, '
            f'"directive": "<why ideas failed and what to improve next round>"|null}}'
        )

        system_prompt = ""
        # TODO (fill in): Write the prompt that reasons over all Councillor verdicts and decides what to do. Pass it the ideas, their per-perspective verdicts with reasons, and the current round number.

        raw, tokens = self._call(
            prompt=user_msg,
            system_prompt=system_prompt,
            response_mime_type="application/json",
        )
        data = json.loads(raw)

        action = "surface_best"
        winner_id = None
        directive = None
        # TODO (implement): Parse the coordinator's JSON response into action, winner_id, and directive.
        # Hint: Use data.get() with safe defaults. action, winner_id, and directive are already declared above with fallback values.

        winner = None
        # TODO (implement): Look up the winner IdeaResult by winner_id and return a RouteSignal. Fall back to the highest-scoring idea if winner_id is missing.
        # Hint: Valid actions: 'advance', 'regenerate', 'surface_best'. winner_id is a string like 'idea_1' — find it in the results list.
        return RouteSignal(action="surface_best", winner=max(results, key=lambda r: r.score) if results else None), 0

    def check_token_budget(self, tokens_used: int, token_budget: int, estimated_cost: int = 500) -> None:
        # TODO (implement): Raise BudgetExceeded if tokens_used + estimated_cost would exceed token_budget.
        # Hint: BudgetExceeded is defined in this file. The 'return' below is the no-op fallback.
        return
