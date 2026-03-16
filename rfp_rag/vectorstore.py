"""
Vector store operations backed by ChromaDB.

Handles persistent storage of document embeddings with metadata,
similarity search, and collection management. ChromaDB was chosen
for zero-infrastructure local operation — no external database needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import chromadb
from rich.console import Console

from .config import VectorStoreConfig
from .ingest import DocumentChunk

console = Console()

# Module-level client cache
_client_cache: dict[str, chromadb.PersistentClient] = {}


@dataclass
class SearchResult:
    """A single search result with text, metadata, and relevance score."""

    text: str
    source_file: str
    chunk_index: int
    page_number: Optional[int]
    similarity_score: float

    def format_attribution(self) -> str:
        """Human-readable source attribution string."""
        parts = [f"[{self.source_file}"]
        if self.page_number is not None:
            parts.append(f", p.{self.page_number}")
        parts.append(f", chunk {self.chunk_index}]")
        return "".join(parts)


def get_client(config: VectorStoreConfig) -> chromadb.PersistentClient:
    """Get or create a persistent ChromaDB client."""
    persist_dir = str(Path(config.persist_directory).resolve())

    if persist_dir not in _client_cache:
        Path(persist_dir).mkdir(parents=True, exist_ok=True)
        _client_cache[persist_dir] = chromadb.PersistentClient(path=persist_dir)

    return _client_cache[persist_dir]


def get_collection(
    config: VectorStoreConfig, collection_name: Optional[str] = None
) -> chromadb.Collection:
    """Get or create a named collection."""
    client = get_client(config)
    name = collection_name or config.default_collection
    return client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},
    )


def store_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
    config: VectorStoreConfig,
    collection_name: Optional[str] = None,
) -> int:
    """
    Store document chunks and their embeddings in the vector store.

    Handles deduplication by chunk_id — re-ingesting the same file
    updates existing chunks rather than creating duplicates.

    Returns the number of chunks stored.
    """
    collection = get_collection(config, collection_name)

    ids = [chunk.chunk_id for chunk in chunks]
    documents = [chunk.text for chunk in chunks]
    metadatas = [chunk.metadata for chunk in chunks]

    # ChromaDB upserts handle both insert and update
    # Process in batches to avoid hitting size limits
    batch_size = 500
    stored = 0

    for i in range(0, len(ids), batch_size):
        batch_end = min(i + batch_size, len(ids))
        collection.upsert(
            ids=ids[i:batch_end],
            embeddings=embeddings[i:batch_end],
            documents=documents[i:batch_end],
            metadatas=metadatas[i:batch_end],
        )
        stored += batch_end - i

    return stored


def search(
    query_embedding: list[float],
    config: VectorStoreConfig,
    collection_name: Optional[str] = None,
    top_k: int = 5,
    similarity_threshold: float = 0.3,
) -> list[SearchResult]:
    """
    Search the vector store for chunks similar to the query.

    Returns results sorted by similarity score (highest first),
    filtered by the minimum similarity threshold.
    """
    collection = get_collection(config, collection_name)

    if collection.count() == 0:
        console.print("[yellow]Collection is empty. Ingest documents first.[/yellow]")
        return []

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    search_results = []

    if results and results["documents"]:
        for doc, meta, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # ChromaDB returns cosine distance; convert to similarity
            similarity = 1 - distance

            if similarity >= similarity_threshold:
                search_results.append(
                    SearchResult(
                        text=doc,
                        source_file=meta.get("source_file", "unknown"),
                        chunk_index=meta.get("chunk_index", 0),
                        page_number=meta.get("page_number"),
                        similarity_score=similarity,
                    )
                )

    return sorted(search_results, key=lambda r: r.similarity_score, reverse=True)


def list_collections(config: VectorStoreConfig) -> list[dict]:
    """List all collections with their document counts."""
    client = get_client(config)
    collections = client.list_collections()

    info = []
    for col in collections:
        collection = client.get_collection(col.name)
        info.append(
            {
                "name": col.name,
                "count": collection.count(),
            }
        )

    return info


def collection_info(
    config: VectorStoreConfig, collection_name: str
) -> Optional[dict]:
    """Get detailed info about a specific collection."""
    client = get_client(config)

    try:
        collection = client.get_collection(collection_name)
    except Exception:
        return None

    # Get unique source files
    all_meta = collection.get(include=["metadatas"])
    source_files = set()
    if all_meta and all_meta["metadatas"]:
        for meta in all_meta["metadatas"]:
            source_files.add(meta.get("source_file", "unknown"))

    return {
        "name": collection_name,
        "total_chunks": collection.count(),
        "source_files": sorted(source_files),
    }


def delete_collection(
    config: VectorStoreConfig, collection_name: str
) -> bool:
    """Delete a collection. Returns True if successful."""
    client = get_client(config)

    try:
        client.delete_collection(collection_name)
        return True
    except Exception as e:
        console.print(f"[red]Error deleting collection: {e}[/red]")
        return False
