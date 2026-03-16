"""
Configuration management for RFP RAG Assistant.

Loads settings from config.yaml and environment variables, providing
a single source of truth for all pipeline parameters.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv


@dataclass
class OllamaConfig:
    model: str = "qwen2.5"
    base_url: str = "http://localhost:11434"
    temperature: float = 0.3


@dataclass
class ClaudeConfig:
    model: str = "claude-sonnet-4-20250514"
    temperature: float = 0.3
    max_tokens: int = 2048
    api_key: Optional[str] = None


@dataclass
class OpenAIConfig:
    model: str = "gpt-4o"
    temperature: float = 0.3
    max_tokens: int = 2048
    api_key: Optional[str] = None


@dataclass
class ChunkingConfig:
    chunk_size: int = 1000
    chunk_overlap: int = 200
    separators: list[str] = field(default_factory=lambda: ["\n\n", "\n", ". ", " "])


@dataclass
class EmbeddingConfig:
    model: str = "all-MiniLM-L6-v2"


@dataclass
class RetrievalConfig:
    top_k: int = 5
    similarity_threshold: float = 0.3


@dataclass
class VectorStoreConfig:
    persist_directory: str = "./chroma_db"
    default_collection: str = "default"


@dataclass
class AppConfig:
    """Top-level application configuration."""

    backend: str = "ollama"
    ollama: OllamaConfig = field(default_factory=OllamaConfig)
    claude: ClaudeConfig = field(default_factory=ClaudeConfig)
    openai: OpenAIConfig = field(default_factory=OpenAIConfig)
    chunking: ChunkingConfig = field(default_factory=ChunkingConfig)
    embedding: EmbeddingConfig = field(default_factory=EmbeddingConfig)
    retrieval: RetrievalConfig = field(default_factory=RetrievalConfig)
    vectorstore: VectorStoreConfig = field(default_factory=VectorStoreConfig)


def load_config(config_path: str = "config.yaml") -> AppConfig:
    """
    Load configuration from YAML file and environment variables.

    Environment variables take precedence over YAML values for API keys.
    Falls back to sensible defaults if no config file is found.
    """
    load_dotenv()

    config = AppConfig()

    config_file = Path(config_path)
    if config_file.exists():
        with open(config_file, "r") as f:
            raw = yaml.safe_load(f) or {}

        llm = raw.get("llm", {})
        config.backend = llm.get("backend", config.backend)

        # Ollama settings
        ollama_raw = llm.get("ollama", {})
        config.ollama = OllamaConfig(
            model=ollama_raw.get("model", config.ollama.model),
            base_url=ollama_raw.get("base_url", config.ollama.base_url),
            temperature=ollama_raw.get("temperature", config.ollama.temperature),
        )

        # Claude settings
        claude_raw = llm.get("claude", {})
        config.claude = ClaudeConfig(
            model=claude_raw.get("model", config.claude.model),
            temperature=claude_raw.get("temperature", config.claude.temperature),
            max_tokens=claude_raw.get("max_tokens", config.claude.max_tokens),
        )

        # OpenAI settings
        openai_raw = llm.get("openai", {})
        config.openai = OpenAIConfig(
            model=openai_raw.get("model", config.openai.model),
            temperature=openai_raw.get("temperature", config.openai.temperature),
            max_tokens=openai_raw.get("max_tokens", config.openai.max_tokens),
        )

        # Chunking settings
        chunking_raw = raw.get("chunking", {})
        config.chunking = ChunkingConfig(
            chunk_size=chunking_raw.get("chunk_size", config.chunking.chunk_size),
            chunk_overlap=chunking_raw.get("chunk_overlap", config.chunking.chunk_overlap),
            separators=chunking_raw.get("separators", config.chunking.separators),
        )

        # Embedding settings
        embed_raw = raw.get("embedding", {})
        config.embedding = EmbeddingConfig(
            model=embed_raw.get("model", config.embedding.model),
        )

        # Retrieval settings
        retrieval_raw = raw.get("retrieval", {})
        config.retrieval = RetrievalConfig(
            top_k=retrieval_raw.get("top_k", config.retrieval.top_k),
            similarity_threshold=retrieval_raw.get(
                "similarity_threshold", config.retrieval.similarity_threshold
            ),
        )

        # Vector store settings
        vs_raw = raw.get("vectorstore", {})
        config.vectorstore = VectorStoreConfig(
            persist_directory=vs_raw.get(
                "persist_directory", config.vectorstore.persist_directory
            ),
            default_collection=vs_raw.get(
                "default_collection", config.vectorstore.default_collection
            ),
        )

    # Environment variables override YAML for sensitive values
    config.claude.api_key = os.getenv("ANTHROPIC_API_KEY")
    config.openai.api_key = os.getenv("OPENAI_API_KEY")

    return config
