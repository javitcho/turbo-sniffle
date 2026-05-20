from .base import BaseAgent
from ..models import IdeaResult

_SYSTEM_PROMPT = """\
You are a pitch writer. Given a winning idea and its council verdicts, write a concise one-page \
pitch for it. Structure:

## [Compelling Title]

**The Idea**
2-3 sentences explaining what it is.

**Why It Works**
Bullet points referencing what the council approved (budget fit, values alignment, feasibility).

**One Risk to Watch**
Acknowledge any FLAG verdicts honestly. If none, say "Council gave this a clean sweep."

**Next Step**
One concrete action to move this forward.

Write in a direct, confident tone. No filler. Under 300 words.
"""


class PitchWriterAgent(BaseAgent):
    def write_pitch(self, winner: IdeaResult) -> tuple[str, int]:
        verdict_summary = "\n".join(
            f"- {v.perspective.upper()} ({v.signal}): {v.reason}"
            for v in winner.verdicts
        )
        user_msg = (
            f"Winning idea: {winner.text}\n\n"
            f"Council verdicts:\n{verdict_summary}"
        )
        return self._call(prompt=user_msg, system_prompt=_SYSTEM_PROMPT)
