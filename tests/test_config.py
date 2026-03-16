"""
Tests for configuration loading and LLM backend factory.

Validates config file parsing, environment variable overrides,
default values, and backend instantiation.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from rfp_rag.config import AppConfig, load_config
from rfp_rag.llm import BACKENDS, create_llm
from rfp_rag.llm.base import BaseLLM


# ---------------------------------------------------------------------------
# Configuration tests
# ---------------------------------------------------------------------------


class TestConfig:
    """Tests for configuration loading."""

    def test_default_config_values(self, tmp_path: Path):
        """Should return sensible defaults when no config file exists."""
        config = load_config(str(tmp_path / "nonexistent.yaml"))
        assert config.backend == "ollama"
        assert config.ollama.model == "qwen2.5"
        assert config.chunking.chunk_size == 1000
        assert config.chunking.chunk_overlap == 200
        assert config.retrieval.top_k == 5

    def test_loads_yaml_values(self, tmp_path: Path):
        """Should correctly parse values from a YAML config file."""
        config_data = {
            "llm": {
                "backend": "claude",
                "ollama": {"model": "llama3.2", "temperature": 0.7},
                "claude": {"model": "claude-opus-4-20250514", "max_tokens": 4096},
            },
            "chunking": {"chunk_size": 500, "chunk_overlap": 100},
            "retrieval": {"top_k": 10, "similarity_threshold": 0.5},
        }

        config_file = tmp_path / "test_config.yaml"
        config_file.write_text(yaml.dump(config_data))

        config = load_config(str(config_file))
        assert config.backend == "claude"
        assert config.ollama.model == "llama3.2"
        assert config.ollama.temperature == 0.7
        assert config.claude.model == "claude-opus-4-20250514"
        assert config.claude.max_tokens == 4096
        assert config.chunking.chunk_size == 500
        assert config.retrieval.top_k == 10
        assert config.retrieval.similarity_threshold == 0.5

    def test_partial_config_uses_defaults(self, tmp_path: Path):
        """Missing sections should fall back to defaults."""
        config_data = {"llm": {"backend": "openai"}}

        config_file = tmp_path / "partial.yaml"
        config_file.write_text(yaml.dump(config_data))

        config = load_config(str(config_file))
        assert config.backend == "openai"
        # Everything else should be default
        assert config.chunking.chunk_size == 1000
        assert config.ollama.model == "qwen2.5"


# ---------------------------------------------------------------------------
# LLM factory tests
# ---------------------------------------------------------------------------


class TestLLMFactory:
    """Tests for backend instantiation."""

    def test_all_backends_registered(self):
        """All expected backends should be in the registry."""
        assert "ollama" in BACKENDS
        assert "claude" in BACKENDS
        assert "openai" in BACKENDS

    def test_unknown_backend_raises(self):
        """Should raise ValueError for unrecognized backend names."""
        config = AppConfig(backend="nonexistent")
        with pytest.raises(ValueError, match="Unknown backend"):
            create_llm(config)

    def test_backend_override(self):
        """Override parameter should take precedence over config."""
        config = AppConfig(backend="claude")
        # Ollama doesn't need an API key, so it should instantiate cleanly
        llm = create_llm(config, backend_override="ollama")
        assert llm.backend_name.startswith("Ollama")

    def test_ollama_instantiates(self):
        """Ollama backend should instantiate without API keys."""
        config = AppConfig(backend="ollama")
        llm = create_llm(config)
        assert isinstance(llm, BaseLLM)
        assert "Ollama" in llm.backend_name

    def test_claude_requires_api_key(self):
        """Claude backend should fail without API key."""
        config = AppConfig(backend="claude")
        config.claude.api_key = None
        with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
            create_llm(config)

    def test_openai_requires_api_key(self):
        """OpenAI backend should fail without API key."""
        config = AppConfig(backend="openai")
        config.openai.api_key = None
        with pytest.raises(ValueError, match="OPENAI_API_KEY"):
            create_llm(config)
