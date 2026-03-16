"""
Anthropic Claude LLM backend.

Uses the Anthropic Python SDK for cloud-based inference.
Requires ANTHROPIC_API_KEY in environment or .env file.
"""

from __future__ import annotations

from typing import Optional

from ..config import ClaudeConfig
from .base import BaseLLM, LLMResponse


class ClaudeLLM(BaseLLM):
    """Cloud LLM inference via Anthropic's Claude API."""

    def __init__(self, config: ClaudeConfig):
        self.config = config

        if not config.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not found. Set it in your .env file "
                "or environment variables."
            )

        import anthropic

        self.client = anthropic.Anthropic(api_key=config.api_key)

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response using Claude."""
        kwargs = {
            "model": self.config.model,
            "max_tokens": self.config.max_tokens,
            "temperature": self.config.temperature,
            "messages": [{"role": "user", "content": prompt}],
        }

        if system_prompt:
            kwargs["system"] = system_prompt

        response = self.client.messages.create(**kwargs)

        return LLMResponse(
            text=response.content[0].text,
            model=self.config.model,
            backend="claude",
            usage={
                "prompt_tokens": response.usage.input_tokens,
                "completion_tokens": response.usage.output_tokens,
            },
        )

    def health_check(self) -> bool:
        """Verify API key is valid with a minimal request."""
        try:
            self.client.messages.create(
                model=self.config.model,
                max_tokens=10,
                messages=[{"role": "user", "content": "ping"}],
            )
            return True
        except Exception:
            return False

    @property
    def backend_name(self) -> str:
        return f"Claude ({self.config.model})"
