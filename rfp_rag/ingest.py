"""
Document ingestion and chunking pipeline.

Handles parsing of PDF, DOCX, TXT, and Markdown files into clean text,
then splits into overlapping chunks with metadata for downstream embedding.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from rich.console import Console

from .config import ChunkingConfig

console = Console()

# Supported file extensions and their parser identifiers
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


@dataclass
class DocumentChunk:
    """A single chunk of text with provenance metadata."""

    text: str
    source_file: str
    chunk_index: int
    page_number: Optional[int] = None
    total_chunks: Optional[int] = None

    @property
    def metadata(self) -> dict:
        """Flat metadata dict for vector store storage."""
        meta = {
            "source_file": self.source_file,
            "chunk_index": self.chunk_index,
        }
        if self.page_number is not None:
            meta["page_number"] = self.page_number
        if self.total_chunks is not None:
            meta["total_chunks"] = self.total_chunks
        return meta

    @property
    def chunk_id(self) -> str:
        """Unique identifier for this chunk."""
        return f"{self.source_file}::chunk_{self.chunk_index}"


def parse_pdf(file_path: Path) -> list[tuple[str, int]]:
    """
    Extract text from a PDF file.

    Returns a list of (text, page_number) tuples, one per page.
    Skips pages with no extractable text (e.g., scanned images without OCR).
    """
    from pypdf import PdfReader

    reader = PdfReader(str(file_path))
    pages = []

    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if text and text.strip():
            pages.append((text.strip(), i + 1))

    return pages


def parse_docx(file_path: Path) -> list[tuple[str, int]]:
    """
    Extract text from a DOCX file.

    Returns all content as a single entry since DOCX doesn't have
    reliable page boundaries without rendering.
    """
    from docx import Document

    doc = Document(str(file_path))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    full_text = "\n\n".join(paragraphs)

    if full_text.strip():
        return [(full_text, 1)]
    return []


def parse_text(file_path: Path) -> list[tuple[str, int]]:
    """Extract text from a plain text or markdown file."""
    text = file_path.read_text(encoding="utf-8", errors="replace")
    if text.strip():
        return [(text.strip(), 1)]
    return []


# Dispatcher mapping extensions to parsers
PARSERS = {
    ".pdf": parse_pdf,
    ".docx": parse_docx,
    ".txt": parse_text,
    ".md": parse_text,
}


def recursive_split(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
    separators: list[str],
) -> list[str]:
    """
    Recursively split text into chunks, trying each separator in order.

    This preserves natural boundaries (paragraphs > lines > sentences > words)
    while keeping chunks close to the target size. Overlap is applied as a
    post-processing step to ensure context isn't lost at chunk boundaries —
    critical for retrieval quality.
    """
    # First, split without overlap to get clean boundaries
    raw_chunks = _split_recursive(text, chunk_size, separators)

    # Then apply overlap between adjacent chunks
    if chunk_overlap <= 0 or len(raw_chunks) <= 1:
        return raw_chunks

    overlapped = [raw_chunks[0]]
    for i in range(1, len(raw_chunks)):
        prev = raw_chunks[i - 1]
        overlap_text = prev[-chunk_overlap:] if len(prev) > chunk_overlap else prev
        overlapped.append(overlap_text + " " + raw_chunks[i])

    return overlapped


def _split_recursive(
    text: str,
    chunk_size: int,
    separators: list[str],
) -> list[str]:
    """
    Internal recursive splitter — produces non-overlapping chunks.

    Tries each separator in order (coarsest first), merges small pieces,
    then recurses with finer separators on any chunk still over the limit.
    Falls back to hard character splitting when no separators remain.
    """
    if len(text) <= chunk_size:
        return [text] if text.strip() else []

    # Find the best separator that actually exists in the text
    separator = None
    remaining_separators = []

    for i, sep in enumerate(separators):
        if sep in text:
            separator = sep
            remaining_separators = separators[i + 1 :]
            break

    # No separator found — hard split by character count
    if separator is None:
        chunks = []
        pos = 0
        while pos < len(text):
            end = min(pos + chunk_size, len(text))
            chunk = text[pos:end]
            if chunk.strip():
                chunks.append(chunk.strip())
            pos = end
        return chunks

    # Split on the chosen separator and merge small pieces
    splits = text.split(separator)
    chunks = []
    current_chunk = ""

    for split in splits:
        piece = split if not current_chunk else separator + split

        if len(current_chunk) + len(piece) <= chunk_size:
            current_chunk += piece
        else:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = split

    # Don't forget the last chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    # Recursively split any chunk still over the limit with finer separators
    final_chunks = []
    for chunk in chunks:
        if len(chunk) > chunk_size:
            if remaining_separators:
                sub_chunks = _split_recursive(chunk, chunk_size, remaining_separators)
                final_chunks.extend(sub_chunks)
            else:
                # Hard fallback: force-split by character count
                pos = 0
                while pos < len(chunk):
                    end = min(pos + chunk_size, len(chunk))
                    piece = chunk[pos:end]
                    if piece.strip():
                        final_chunks.append(piece.strip())
                    pos = end
        else:
            final_chunks.append(chunk)

    return final_chunks


def ingest_file(
    file_path: Path, chunking_config: ChunkingConfig
) -> list[DocumentChunk]:
    """
    Parse and chunk a single file into DocumentChunk objects.

    Each chunk carries metadata about its source file, position, and
    page number (when available) for downstream attribution.
    """
    ext = file_path.suffix.lower()

    if ext not in PARSERS:
        console.print(f"  [yellow]Skipping unsupported file: {file_path.name}[/yellow]")
        return []

    parser = PARSERS[ext]
    try:
        pages = parser(file_path)
    except Exception as e:
        console.print(f"  [red]Error parsing {file_path.name}: {e}[/red]")
        return []

    if not pages:
        console.print(f"  [yellow]No text extracted from: {file_path.name}[/yellow]")
        return []

    # Chunk each page independently to preserve page attribution
    all_chunks = []
    global_index = 0

    for page_text, page_num in pages:
        text_chunks = recursive_split(
            page_text,
            chunking_config.chunk_size,
            chunking_config.chunk_overlap,
            chunking_config.separators,
        )

        for chunk_text in text_chunks:
            all_chunks.append(
                DocumentChunk(
                    text=chunk_text,
                    source_file=file_path.name,
                    chunk_index=global_index,
                    page_number=page_num,
                )
            )
            global_index += 1

    # Backfill total chunk count
    for chunk in all_chunks:
        chunk.total_chunks = len(all_chunks)

    return all_chunks


def ingest_path(
    path: Path, chunking_config: ChunkingConfig
) -> list[DocumentChunk]:
    """
    Ingest a file or directory of files.

    For directories, recursively finds all supported file types.
    Returns a flat list of all chunks across all files.
    """
    if path.is_file():
        console.print(f"[blue]Ingesting:[/blue] {path.name}")
        chunks = ingest_file(path, chunking_config)
        console.print(f"  → {len(chunks)} chunks extracted")
        return chunks

    if path.is_dir():
        all_chunks = []
        files = sorted(
            f for f in path.rglob("*") if f.suffix.lower() in SUPPORTED_EXTENSIONS
        )

        if not files:
            console.print(f"[yellow]No supported files found in {path}[/yellow]")
            return []

        console.print(f"[blue]Found {len(files)} files to ingest[/blue]")

        for file_path in files:
            console.print(f"  [blue]Ingesting:[/blue] {file_path.name}")
            chunks = ingest_file(file_path, chunking_config)
            console.print(f"    → {len(chunks)} chunks")
            all_chunks.extend(chunks)

        console.print(
            f"[green]Total: {len(all_chunks)} chunks from {len(files)} files[/green]"
        )
        return all_chunks

    console.print(f"[red]Path not found: {path}[/red]")
    return []
