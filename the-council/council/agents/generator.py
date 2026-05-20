import json
from .base import BaseAgent

_SYSTEM_PROMPT = """\
You are an idea generator. Given a theme and optional directive, produce exactly 2 distinct, \
creative, and concrete ideas. Return only valid JSON — no markdown fences, no commentary.

Output format:
{
  "idea_1": "full description of the first idea",
  "idea_2": "full description of the second idea"
}

Rules:
- Each idea must be self-contained and at least 2 sentences.
- Ideas must be meaningfully different from each other.
- If a directive is provided, let it shape the ideas (avoid what failed, lean into what was praised).
"""


class GeneratorAgent(BaseAgent):
    def generate(self, theme: str, directive: str | None = None) -> tuple[dict[str, str], int]:
        user_msg = f"Theme: {theme}"
        if directive:
            user_msg += f"\n\nDirective from previous round: {directive}"

        raw, tokens = self._call(
            prompt=user_msg,
            system_prompt=_SYSTEM_PROMPT,
            response_mime_type="application/json",
        )

        data = json.loads(raw)
        return {
            "idea_1": data.get("idea_1", ""),
            "idea_2": data.get("idea_2", ""),
        }, tokens
