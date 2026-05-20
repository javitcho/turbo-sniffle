import json
from .base import BaseAgent
from ..models import Verdict, IdeaResult, RouteSignal

_MAX_SCORE = 6  # 3 perspectives × PASS(2) = 6
_PASS_THRESHOLD = 4  # majority PASS = at least 2 PASS verdicts out of 3


class BudgetExceeded(Exception):
    pass


class CoordinatorAgent(BaseAgent):

    # ##SOLUTION_START: coordinator_input_validator##
    def validate_input(self, theme: str) -> RouteSignal:
        system_prompt = (
            "You are an input validator. Determine if the given theme is coherent and suitable "
            "for idea generation. Reject gibberish, offensive content, or themes with no clear "
            "direction. Return only valid JSON: {\"valid\": true|false, \"reason\": \"<one sentence>\"}"
        )
        raw, tokens = self._call(
            prompt=f"Theme: {theme}",
            system_prompt=system_prompt,
            response_mime_type="application/json",
        )
        data = json.loads(raw)
        if not data.get("valid", False):
            return RouteSignal(action="reject_input", directive=data.get("reason", "Invalid input.")), tokens
        return RouteSignal(action="advance"), tokens
    # ##SOLUTION_END: coordinator_input_validator##

    # ##SOLUTION_START: coordinator_output_parser##
    def parse_councillor_output(self, results: list[IdeaResult]) -> list[IdeaResult]:
        parsed = []
        for result in results:
            if not result.verdicts:
                continue
            valid_signals = {"PASS", "FLAG", "KILL"}
            clean_verdicts = [
                v for v in result.verdicts if v.signal in valid_signals
            ]
            if not clean_verdicts:
                continue
            result.verdicts = clean_verdicts
            result.compute_score()
            parsed.append(result)
        return parsed
    # ##SOLUTION_END: coordinator_output_parser##

    # ##SOLUTION_START: coordinator_aggregation##
    def aggregate_verdicts(self, results: list[IdeaResult]) -> dict[str, str]:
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
    # ##SOLUTION_END: coordinator_aggregation##

    # ##SOLUTION_START: coordinator_routing##
    def route(
        self,
        results: list[IdeaResult],
        round_number: int,
        max_rounds: int,
    ) -> RouteSignal:
        aggregation = self.aggregate_verdicts(results)
        passing = [r for r in results if aggregation.get(r.idea_id) == "PASS"]

        if passing:
            best = max(passing, key=lambda r: r.score)
            return RouteSignal(action="advance", winner=best)

        if round_number >= max_rounds:
            best = max(results, key=lambda r: r.score)
            return RouteSignal(action="surface_best", winner=best)

        kill_reasons = []
        for result in results:
            for v in result.verdicts:
                if v.signal == "KILL":
                    kill_reasons.append(f"{result.idea_id}/{v.perspective}: {v.reason}")

        directive = (
            "Previous ideas were rejected. Address these specific concerns in your next ideas:\n"
            + "\n".join(kill_reasons)
        )
        return RouteSignal(action="regenerate", directive=directive)
    # ##SOLUTION_END: coordinator_routing##

    # ##SOLUTION_START: coordinator_token_budget##
    def check_token_budget(self, tokens_used: int, token_budget: int, estimated_cost: int = 500) -> None:
        if tokens_used + estimated_cost > token_budget:
            raise BudgetExceeded(
                f"Token budget exceeded: {tokens_used} used of {token_budget} limit."
            )
    # ##SOLUTION_END: coordinator_token_budget##
