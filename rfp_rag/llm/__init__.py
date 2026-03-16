"""
LLM backend factory.

Provides a single entry point to instantiate any supported backend
from configuration. Adding a new backend means:
  1. Implement BaseLLM in a new module
  2. Add it to the BACKENDS registry below
"""

from __future__ import annotations

from ..config import AppConfig
from .base import BaseLLM
from .claude import ClaudeLLM
from .ollama import OllamaLLM
from .openai_llm import OpenAILLM

# Registry of available backends
BACKENDS = {
    "ollama": lambda config: OllamaLLM(config.ollama),
    "claude": lambda config: ClaudeLLM(config.claude),
    "openai": lambda config: OpenAILLM(config.openai),
}


def create_llm(config: AppConfig, backend_override: str | None = None) -> BaseLLM:
    """
    Create an LLM instance from configuration.

    Args:
        config: Full application configuration.
        backend_override: If provided, overrides config.backend.

    Returns:
        An initialized LLM backend ready for generation.

    Raises:
        ValueError: If the requested backend is not supported.
    """
    backend = backend_override or config.backend

    if backend not in BACKENDS:
        available = ", ".join(sorted(BACKENDS.keys()))
        raise ValueError(
            f"Unknown backend '{backend}'. Available backends: {available}"
        )

    return BACKENDS[backend](config)
