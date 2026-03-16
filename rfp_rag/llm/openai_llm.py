"""
OpenAI LLM backend.

Uses the OpenAI Python SDK for cloud-based inference.
Requires OPENAI_API_KEY in environment or .env file.
"""

from __future__ import annotations

from typing import Optional

from ..config import OpenAIConfig
from .base import BaseLLM, LLMResponse


class OpenAILLM(BaseLLM):
    """Cloud LLM inference via OpenAI's API."""

    def __init__(self, config: OpenAIConfig):
        self.config = config

        if not config.api_key:
            raise ValueError(
                "OPENAI_API_KEY not found. Set it in your .env file "
                "or environment variables."
            )

        from openai import OpenAI

        self.client = OpenAI(api_key=config.api_key)

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response using OpenAI."""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=self.config.model,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
        )

        choice = response.choices[0]

        return LLMResponse(
            text=choice.message.content,
            model=self.config.model,
            backend="openai",
            usage={
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
            },
        )

    def health_check(self) -> bool:
        """Verify API key is valid with a minimal request."""
        try:
            self.client.chat.completions.create(
                model=self.config.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception:
            return False

    @property
    def backend_name(self) -> str:
        return f"OpenAI ({self.config.model})"
