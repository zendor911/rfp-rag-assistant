"""
Ollama LLM backend for local model inference.

Communicates with a locally running Ollama server via its REST API.
No API key required — just Ollama installed and a model pulled.
"""

from __future__ import annotations

from typing import Optional

import requests

from ..config import OllamaConfig
from .base import BaseLLM, LLMResponse


class OllamaLLM(BaseLLM):
    """Local LLM inference via Ollama."""

    def __init__(self, config: OllamaConfig):
        self.config = config
        self.api_url = f"{config.base_url.rstrip('/')}/api/chat"

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response using the local Ollama model."""
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.config.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.config.temperature,
            },
        }

        try:
            response = requests.post(self.api_url, json=payload, timeout=120)
            response.raise_for_status()
            data = response.json()

            return LLMResponse(
                text=data["message"]["content"],
                model=self.config.model,
                backend="ollama",
                usage={
                    "prompt_tokens": data.get("prompt_eval_count", 0),
                    "completion_tokens": data.get("eval_count", 0),
                },
            )

        except requests.ConnectionError:
            raise ConnectionError(
                f"Cannot connect to Ollama at {self.config.base_url}. "
                "Is Ollama running? Start it with: ollama serve"
            )
        except requests.HTTPError as e:
            raise RuntimeError(f"Ollama API error: {e.response.text}")

    def health_check(self) -> bool:
        """Check if Ollama is running and the model is available."""
        try:
            tags_url = f"{self.config.base_url.rstrip('/')}/api/tags"
            response = requests.get(tags_url, timeout=5)
            response.raise_for_status()

            models = response.json().get("models", [])
            available = [m["name"].split(":")[0] for m in models]

            return self.config.model in available

        except Exception:
            return False

    @property
    def backend_name(self) -> str:
        return f"Ollama ({self.config.model})"
