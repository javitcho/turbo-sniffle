import re
import time
import ollama

MODEL = "gemma4:31b-cloud"
_RATE_LIMIT_SLEEP = 1


class BaseAgent:
    def __init__(self, model: str = MODEL):
        self.model = model
        self.client = ollama.Client()

    def _call(
        self,
        prompt: str,
        system_prompt: str = "",
        response_mime_type: str | None = None,
        tools: list | None = None,
    ) -> tuple[str, int]:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat(model=self.model, messages=messages)

        done_reason = getattr(response, "done_reason", None)
        if done_reason and done_reason not in ("stop", "length"):
            raise RuntimeError(f"Ollama call failed: done_reason={done_reason}")

        text = response.message.content or ""
        if response_mime_type:
            m = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
            if m:
                text = m.group(1).strip()
        tokens = (getattr(response, "eval_count", 0) or 0) + (getattr(response, "prompt_eval_count", 0) or 0)

        time.sleep(_RATE_LIMIT_SLEEP)
        return text, tokens
