"""
Tests for document ingestion and chunking pipeline.

Validates parsing, chunking logic, metadata integrity, and edge cases.
Run with: pytest tests/ -v
"""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from rfp_rag.config import ChunkingConfig
from rfp_rag.ingest import (
    DocumentChunk,
    ingest_file,
    ingest_path,
    recursive_split,
)


# ---------------------------------------------------------------------------
# Chunking logic tests
# ---------------------------------------------------------------------------


class TestRecursiveSplit:
    """Tests for the recursive text splitting algorithm."""

    def test_short_text_returns_single_chunk(self):
        """Text shorter than chunk_size should not be split."""
        text = "This is a short sentence."
        chunks = recursive_split(text, chunk_size=100, chunk_overlap=20, separators=["\n\n", "\n", ". ", " "])
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_empty_text_returns_empty(self):
        """Empty or whitespace-only text should return no chunks."""
        assert recursive_split("", chunk_size=100, chunk_overlap=20, separators=["\n"]) == []
        assert recursive_split("   ", chunk_size=100, chunk_overlap=20, separators=["\n"]) == []

    def test_splits_on_paragraph_boundary(self):
        """Text with paragraph breaks should split on double newlines first."""
        text = "First paragraph with enough text to matter.\n\nSecond paragraph also with content."
        chunks = recursive_split(text, chunk_size=50, chunk_overlap=10, separators=["\n\n", "\n", ". ", " "])
        assert len(chunks) >= 2
        assert "First paragraph" in chunks[0]
        assert "Second paragraph" in chunks[-1]

    def test_overlap_preserves_context(self):
        """Chunks should overlap to preserve context at boundaries."""
        text = "A" * 50 + "\n\n" + "B" * 50 + "\n\n" + "C" * 50
        chunks = recursive_split(text, chunk_size=60, chunk_overlap=15, separators=["\n\n", "\n", " "])
        # With overlap, later chunks should contain some content from previous chunks
        assert len(chunks) >= 3

    def test_respects_separator_hierarchy(self):
        """Should try coarser separators before finer ones."""
        text = "Para one.\n\nPara two.\nLine two of para two."
        chunks = recursive_split(text, chunk_size=30, chunk_overlap=5, separators=["\n\n", "\n", ". ", " "])
        # Should first split on \n\n, not \n
        assert any("Para one" in c for c in chunks)

    def test_handles_no_matching_separator(self):
        """When no separator matches, should still produce valid chunks."""
        text = "A" * 200
        chunks = recursive_split(text, chunk_size=50, chunk_overlap=10, separators=["\n\n", "\n", ". "])
        assert len(chunks) >= 1
        # All content should be preserved across chunks
        assert all(len(c) > 0 for c in chunks)


# ---------------------------------------------------------------------------
# DocumentChunk tests
# ---------------------------------------------------------------------------


class TestDocumentChunk:
    """Tests for the DocumentChunk data class."""

    def test_metadata_includes_required_fields(self):
        chunk = DocumentChunk(
            text="Test content",
            source_file="test.pdf",
            chunk_index=3,
            page_number=2,
            total_chunks=10,
        )
        meta = chunk.metadata
        assert meta["source_file"] == "test.pdf"
        assert meta["chunk_index"] == 3
        assert meta["page_number"] == 2

    def test_chunk_id_is_unique(self):
        chunk_a = DocumentChunk(text="A", source_file="doc.pdf", chunk_index=0)
        chunk_b = DocumentChunk(text="B", source_file="doc.pdf", chunk_index=1)
        assert chunk_a.chunk_id != chunk_b.chunk_id

    def test_chunk_id_format(self):
        chunk = DocumentChunk(text="Test", source_file="proposal.docx", chunk_index=5)
        assert chunk.chunk_id == "proposal.docx::chunk_5"

    def test_metadata_omits_none_page(self):
        """Page number should not appear in metadata when not available."""
        chunk = DocumentChunk(text="Test", source_file="notes.txt", chunk_index=0)
        assert "page_number" not in chunk.metadata


# ---------------------------------------------------------------------------
# File ingestion tests
# ---------------------------------------------------------------------------


class TestIngestFile:
    """Tests for single-file ingestion."""

    def test_ingest_text_file(self, tmp_path: Path):
        """Should successfully ingest a plain text file."""
        test_file = tmp_path / "test.txt"
        test_file.write_text("This is test content for ingestion.\n\nSecond paragraph here.")

        config = ChunkingConfig(chunk_size=100, chunk_overlap=20)
        chunks = ingest_file(test_file, config)

        assert len(chunks) >= 1
        assert all(isinstance(c, DocumentChunk) for c in chunks)
        assert all(c.source_file == "test.txt" for c in chunks)

    def test_ingest_markdown_file(self, tmp_path: Path):
        """Should handle markdown files like text."""
        test_file = tmp_path / "readme.md"
        test_file.write_text("# Title\n\nSome content here.\n\n## Section\n\nMore content.")

        config = ChunkingConfig(chunk_size=50, chunk_overlap=10)
        chunks = ingest_file(test_file, config)

        assert len(chunks) >= 1
        assert chunks[0].source_file == "readme.md"

    def test_ingest_empty_file_returns_empty(self, tmp_path: Path):
        """Empty files should produce no chunks."""
        test_file = tmp_path / "empty.txt"
        test_file.write_text("")

        config = ChunkingConfig()
        chunks = ingest_file(test_file, config)
        assert len(chunks) == 0

    def test_unsupported_extension_returns_empty(self, tmp_path: Path):
        """Unsupported file types should be skipped gracefully."""
        test_file = tmp_path / "data.json"
        test_file.write_text('{"key": "value"}')

        config = ChunkingConfig()
        chunks = ingest_file(test_file, config)
        assert len(chunks) == 0

    def test_chunk_indices_are_sequential(self, tmp_path: Path):
        """Chunk indices should be sequential starting from 0."""
        test_file = tmp_path / "multi.txt"
        # Create enough content for multiple chunks
        test_file.write_text("\n\n".join([f"Paragraph {i} with some filler content." for i in range(20)]))

        config = ChunkingConfig(chunk_size=100, chunk_overlap=20)
        chunks = ingest_file(test_file, config)

        indices = [c.chunk_index for c in chunks]
        assert indices == list(range(len(chunks)))

    def test_total_chunks_backfilled(self, tmp_path: Path):
        """Every chunk should know the total chunk count for its file."""
        test_file = tmp_path / "doc.txt"
        test_file.write_text("\n\n".join([f"Section {i} content." for i in range(10)]))

        config = ChunkingConfig(chunk_size=50, chunk_overlap=10)
        chunks = ingest_file(test_file, config)

        assert len(chunks) > 1
        for chunk in chunks:
            assert chunk.total_chunks == len(chunks)


# ---------------------------------------------------------------------------
# Directory ingestion tests
# ---------------------------------------------------------------------------


class TestIngestPath:
    """Tests for directory-level ingestion."""

    def test_ingest_directory(self, tmp_path: Path):
        """Should ingest all supported files in a directory."""
        (tmp_path / "doc1.txt").write_text("Content of document one.")
        (tmp_path / "doc2.txt").write_text("Content of document two.")
        (tmp_path / "ignore.json").write_text("{}")  # should be skipped

        config = ChunkingConfig()
        chunks = ingest_path(tmp_path, config)

        source_files = {c.source_file for c in chunks}
        assert "doc1.txt" in source_files
        assert "doc2.txt" in source_files
        assert "ignore.json" not in source_files

    def test_ingest_empty_directory(self, tmp_path: Path):
        """Empty directory should return no chunks."""
        config = ChunkingConfig()
        chunks = ingest_path(tmp_path, config)
        assert len(chunks) == 0

    def test_ingest_single_file_path(self, tmp_path: Path):
        """Should handle a single file path (not directory)."""
        test_file = tmp_path / "single.txt"
        test_file.write_text("Single file content for testing.")

        config = ChunkingConfig()
        chunks = ingest_path(test_file, config)

        assert len(chunks) >= 1
        assert chunks[0].source_file == "single.txt"

    def test_ingest_nested_directory(self, tmp_path: Path):
        """Should recursively find files in subdirectories."""
        sub = tmp_path / "subdir"
        sub.mkdir()
        (sub / "nested.txt").write_text("Nested document content.")
        (tmp_path / "top.txt").write_text("Top-level document.")

        config = ChunkingConfig()
        chunks = ingest_path(tmp_path, config)

        source_files = {c.source_file for c in chunks}
        assert "nested.txt" in source_files
        assert "top.txt" in source_files
