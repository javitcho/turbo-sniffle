import os
import time
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()

_RATE_LIMIT_SLEEP = 12  # seconds between calls to stay within 5 RPM


class BaseAgent:
    def __init__(self, model: str = "gemini-3.1-flash-lite"):
        self.model = model
        self.client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

    def _call(
        self,
        prompt: str,
        system_prompt: str = "",
        response_mime_type: str | None = None,
    ) -> tuple[str, int]:
        config_kwargs: dict = {}
        if system_prompt:
            config_kwargs["system_instruction"] = system_prompt
        if response_mime_type:
            config_kwargs["response_mime_type"] = response_mime_type

        config = types.GenerateContentConfig(**config_kwargs) if config_kwargs else None

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config,
        )

        text = response.text or ""
        tokens = 0
        if response.usage_metadata:
            tokens = (response.usage_metadata.total_token_count or 0)

        time.sleep(_RATE_LIMIT_SLEEP)
        return text, tokens
