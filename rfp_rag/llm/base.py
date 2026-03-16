"""
Abstract base class for LLM backends.

Defines the contract that all backends must implement, enabling
clean swapping between Ollama, Claude, and OpenAI without changing
any upstream code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class LLMResponse:
    """Standardized response from any LLM backend."""

    text: str
    model: str
    backend: str
    usage: Optional[dict] = None

    def __str__(self) -> str:
        return self.text


class BaseLLM(ABC):
    """Abstract LLM interface. All backends implement this."""

    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """
        Generate a response from the LLM.

        Args:
            prompt: The user/query prompt with retrieved context.
            system_prompt: System-level instructions for response style.

        Returns:
            Standardized LLMResponse object.
        """
        ...

    @abstractmethod
    def health_check(self) -> bool:
        """Verify the backend is reachable and functional."""
        ...

    @property
    @abstractmethod
    def backend_name(self) -> str:
        """Human-readable backend identifier."""
        ...
