from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from configs import get_settings
from libs.logging import log_event

if TYPE_CHECKING:
    from openai import AsyncOpenAI


class LLMClient:
    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def enabled(self) -> bool:
        return bool(self.settings.openai_api_key)

    async def generate_json(self, job_id: str, system_prompt: str, payload: dict[str, Any]) -> str:
        if not self.enabled:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        started = time.perf_counter()
        request_body = self._request_body(system_prompt, payload)
        content = await self._create_chat_completion(request_body)
        latency_ms = int((time.perf_counter() - started) * 1000)
        self._log_call(job_id, request_body, content, latency_ms)
        return content

    def _request_body(self, system_prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        return {
            "model": self.settings.openai_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": self._json_prompt(payload)},
            ],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }

    async def _create_chat_completion(self, request_body: dict[str, Any]) -> str:
        client = self._client()
        try:
            response = await client.chat.completions.create(**request_body)
            return response.choices[0].message.content or ""
        finally:
            await client.close()

    def _client(self) -> "AsyncOpenAI":
        from openai import AsyncOpenAI

        return AsyncOpenAI(
            api_key=self.settings.openai_api_key,
            base_url=self.settings.openai_base_url.rstrip("/"),
            timeout=self.settings.llm_timeout_seconds,
        )

    def _log_call(self, job_id: str, request_body: dict[str, Any], content: str, latency_ms: int) -> None:
        log_event(
            "llm.call",
            job_id=job_id,
            model=self.settings.openai_model,
            prompt=request_body,
            response=content,
            latency_ms=latency_ms,
        )

    def _json_prompt(self, payload: dict[str, Any]) -> str:
        import json

        return json.dumps(payload, ensure_ascii=False)
