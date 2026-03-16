"""
Embedding generation using sentence-transformers.

Runs locally with no API key required. The all-MiniLM-L6-v2 model
provides a good balance of quality and speed for document retrieval,
producing 384-dimensional embeddings.
"""

from __future__ import annotations

from typing import Optional

from sentence_transformers import SentenceTransformer

from .config import EmbeddingConfig

# Module-level cache to avoid reloading the model on every call
_model_cache: dict[str, SentenceTransformer] = {}


def get_model(config: EmbeddingConfig) -> SentenceTransformer:
    """
    Load or retrieve cached sentence transformer model.

    Models are cached in memory after first load since initialization
    is the expensive step — subsequent calls return instantly.
    """
    if config.model not in _model_cache:
        _model_cache[config.model] = SentenceTransformer(config.model)
    return _model_cache[config.model]


def embed_texts(
    texts: list[str],
    config: EmbeddingConfig,
    batch_size: int = 64,
    show_progress: bool = True,
) -> list[list[float]]:
    """
    Generate embeddings for a list of text strings.

    Args:
        texts: List of text strings to embed.
        config: Embedding configuration with model name.
        batch_size: Number of texts to process per batch.
        show_progress: Whether to display a progress bar.

    Returns:
        List of embedding vectors (each a list of floats).
    """
    model = get_model(config)
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=show_progress,
        normalize_embeddings=True,
    )
    return embeddings.tolist()


def embed_query(query: str, config: EmbeddingConfig) -> list[float]:
    """
    Generate embedding for a single query string.

    Separated from batch embedding for clarity and because query
    embedding doesn't need batching or progress bars.
    """
    model = get_model(config)
    embedding = model.encode(query, normalize_embeddings=True)
    return embedding.tolist()
