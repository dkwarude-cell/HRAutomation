import json
import re
from typing import Optional, Any

import httpx

from app.config import settings


class LLMService:
    def __init__(self):
        self.base_url = settings.openrouter_base_url
        self.api_key = settings.openrouter_api_key
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "HTTP-Referer": "https://aria.redrob.io",
            "X-Title": "ARIA Recruitment Intelligence",
            "Content-Type": "application/json",
        }

    @property
    def configured(self) -> bool:
        return bool((self.api_key or "").strip())

    async def chat_completion(
        self,
        model: str,
        messages: list[dict],
        response_format: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 2048,
    ) -> str:
        if not self.configured:
            # Fail before any network call: prompts contain candidate personal data and
            # must not be sent to a third party that will only reject them.
            from app.agents.base_agent import LLMUnavailableError
            raise LLMUnavailableError("OPENROUTER_API_KEY is not set")
        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format == "json_object":
            payload["response_format"] = {"type": "json_object"}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    def parse_json_response(self, raw: str) -> dict:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r'\{.*\}', raw, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
        return {}


llm_service = LLMService()
