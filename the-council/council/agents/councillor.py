import json
from pathlib import Path
from google.genai import types
from .base import BaseAgent
from ..models import Verdict, IdeaResult

_SKILLS_DIR = Path(__file__).parent.parent / "skills"

_PERSONA_PLACEHOLDER = """\
### YOUR COUNCILLOR PERSONA
[Add here: how aggressive should this reviewer be? What's the default tone?
What domain expertise does it bring?]
"""

_BASE_INSTRUCTIONS = """\
You are The Council — a structured idea reviewer. You evaluate each idea from three distinct \
perspectives loaded below. Return only valid JSON matching the exact schema. No markdown, no prose.

Output schema:
{
  "idea_1": {
    "budget":      {"verdict": "PASS"|"FLAG"|"KILL", "reason": "<one sentence>"},
    "values":      {"verdict": "PASS"|"FLAG"|"KILL", "reason": "<one sentence>"},
    "feasibility": {"verdict": "PASS"|"FLAG"|"KILL", "reason": "<one sentence>"}
  },
  "idea_2": {
    "budget":      {"verdict": "PASS"|"FLAG"|"KILL", "reason": "<one sentence>"},
    "values":      {"verdict": "PASS"|"FLAG"|"KILL", "reason": "<one sentence>"},
    "feasibility": {"verdict": "PASS"|"FLAG"|"KILL", "reason": "<one sentence>"}
  }
}

Verdict definitions:
- PASS: satisfies this perspective's constraints
- FLAG: raises a concern but not a dealbreaker; needs attention
- KILL: violates this perspective's core constraint; idea should not advance
"""


class CouncillorAgent(BaseAgent):

    def _load_skills(self) -> str:
        # ##SOLUTION_START: councillor_skill_loader##
        parts = []
        for skill_file in sorted(_SKILLS_DIR.glob("*.md")):
            parts.append(skill_file.read_text())
        return "\n\n---\n\n".join(parts)
        # ##SOLUTION_END: councillor_skill_loader##
        return ""

    def _build_system_prompt(self) -> str:
        skills = self._load_skills()
        # ##SOLUTION_START: councillor_system_prompt##
        return "\n\n".join([_PERSONA_PLACEHOLDER, _BASE_INSTRUCTIONS, skills])
        # ##SOLUTION_END: councillor_system_prompt##
        return ""

    def _validate_output(self, data: dict) -> bool:
        # ##SOLUTION_START: councillor_output_validator##
        required_perspectives = {"budget", "values", "feasibility"}
        valid_verdicts = {"PASS", "FLAG", "KILL"}
        for idea_key in ("idea_1", "idea_2"):
            if idea_key not in data:
                return False
            idea_data = data[idea_key]
            if not isinstance(idea_data, dict):
                return False
            for perspective in required_perspectives:
                if perspective not in idea_data:
                    return False
                entry = idea_data[perspective]
                if not isinstance(entry, dict):
                    return False
                if "verdict" not in entry or "reason" not in entry:
                    return False
                if entry["verdict"] not in valid_verdicts:
                    return False
        return True
        # ##SOLUTION_END: councillor_output_validator##
        return True

    def evaluate(self, ideas: dict[str, str]) -> tuple[list[IdeaResult], int]:
        system_prompt = self._build_system_prompt()
        user_msg = (
            f"Evaluate the following two ideas:\n\n"
            f"idea_1: {ideas['idea_1']}\n\n"
            f"idea_2: {ideas['idea_2']}"
        )

        #grounding_tools = [types.Tool(google_search=types.GoogleSearch())]
        raw, tokens = self._call(
            prompt=user_msg,
            system_prompt=system_prompt,
            response_mime_type="application/json",
            #tools=grounding_tools,
        )

        data = json.loads(raw)
        if isinstance(data, list):
            data = data[0]

        if not self._validate_output(data):
            raise ValueError(f"Councillor returned malformed output: {raw[:300]}")

        results: list[IdeaResult] = []
        for idea_key, idea_text in ideas.items():
            verdicts = []
            for perspective in ("budget", "values", "feasibility"):
                entry = data[idea_key][perspective]
                verdicts.append(Verdict(
                    perspective=perspective,
                    signal=entry["verdict"],
                    reason=entry["reason"],
                ))
            result = IdeaResult(idea_id=idea_key, text=idea_text, verdicts=verdicts)
            result.compute_score()
            results.append(result)

        return results, tokens
