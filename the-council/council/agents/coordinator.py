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
        # ##SOLUTION_START: coordinator_input_validator##
        system_prompt = (
            "You are an input validator. Determine if the given theme is coherent and suitable "
            "for idea generation. Reject gibberish, offensive content, or themes with no clear "
            "direction. Return only valid JSON: {\"valid\": true|false, \"reason\": \"<one sentence>\"}"
        )
        # ##SOLUTION_END: coordinator_input_validator##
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
        # ##SOLUTION_START: coordinator_aggregation##
        system_prompt = (
            "You are a ruthless but fair product strategist. Your job is to decide whether any idea "
            "survived council scrutiny well enough to pitch. Use the verdict reasons, not just signal "
            "counts — a well-reasoned FLAG may still advance if the other perspectives passed strongly. "
            "On the final round, always surface the best survivor regardless of verdicts. "
            "Return only valid JSON matching the schema exactly. No markdown, no prose."
        )
        # ##SOLUTION_END: coordinator_aggregation##

        raw, tokens = self._call(
            prompt=user_msg,
            system_prompt=system_prompt,
            response_mime_type="application/json",
        )
        data = json.loads(raw)

        action = "surface_best"
        winner_id = None
        directive = None
        # ##SOLUTION_START: coordinator_output_parser##
        action = data.get("action", "regenerate")
        winner_id = data.get("winner_idea_id")
        directive = data.get("directive")
        # ##SOLUTION_END: coordinator_output_parser##

        winner = None
        # ##SOLUTION_START: coordinator_routing##
        if winner_id:
            winner = next((r for r in results if r.idea_id == winner_id), None)
        if winner is None and action in ("advance", "surface_best") and results:
            winner = max(results, key=lambda r: r.score)
        return RouteSignal(action=action, directive=directive, winner=winner), tokens
        # ##SOLUTION_END: coordinator_routing##
        return RouteSignal(action="surface_best", winner=max(results, key=lambda r: r.score) if results else None), 0

    def check_token_budget(self, tokens_used: int, token_budget: int, estimated_cost: int = 500) -> None:
        # ##SOLUTION_START: coordinator_token_budget##
        if tokens_used + estimated_cost > token_budget:
            raise BudgetExceeded(
                f"Token budget exceeded: {tokens_used} used of {token_budget} limit."
            )
        # ##SOLUTION_END: coordinator_token_budget##
        return
