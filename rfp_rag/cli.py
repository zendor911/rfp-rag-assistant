"""
CLI interface for the RFP RAG Assistant.

Provides commands for document ingestion, querying, and collection
management. Designed to be intuitive for both quick one-off queries
and integration into proposal development workflows.

Usage:
    python -m rfp_rag.cli ingest <path>
    python -m rfp_rag.cli query "your question here"
    python -m rfp_rag.cli collections list
"""

from __future__ import annotations

from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from .config import load_config
from .embeddings import embed_texts
from .ingest import ingest_path
from .retriever import Retriever, display_response
from .vectorstore import (
    collection_info,
    delete_collection,
    list_collections,
    store_chunks,
)

console = Console()


@click.group()
@click.option(
    "--config",
    "config_path",
    default="config.yaml",
    help="Path to configuration file.",
    type=click.Path(),
)
@click.pass_context
def cli(ctx: click.Context, config_path: str) -> None:
    """RFP RAG Assistant — AI-powered proposal response drafting."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config(config_path)


# ---------------------------------------------------------------------------
# Ingest command
# ---------------------------------------------------------------------------


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option(
    "--collection",
    "-c",
    default=None,
    help="Collection name (default: from config).",
)
@click.pass_context
def ingest(ctx: click.Context, path: str, collection: str | None) -> None:
    """Ingest documents from a file or directory into the vector store."""
    config = ctx.obj["config"]
    target = Path(path)

    console.print()
    console.print("[bold blue]RFP RAG Assistant — Document Ingestion[/bold blue]")
    console.print()

    # Parse and chunk documents
    chunks = ingest_path(target, config.chunking)

    if not chunks:
        console.print("[yellow]No chunks to store. Check your files.[/yellow]")
        return

    # Generate embeddings
    console.print()
    console.print(f"[blue]Generating embeddings for {len(chunks)} chunks...[/blue]")
    texts = [chunk.text for chunk in chunks]
    embeddings = embed_texts(texts, config.embedding)

    # Store in vector store
    col_name = collection or config.vectorstore.default_collection
    console.print(f"[blue]Storing in collection: {col_name}[/blue]")
    stored = store_chunks(chunks, embeddings, config.vectorstore, col_name)

    console.print()
    console.print(
        f"[bold green]Done! {stored} chunks stored in '{col_name}'.[/bold green]"
    )


# ---------------------------------------------------------------------------
# Query command
# ---------------------------------------------------------------------------


@cli.command()
@click.argument("question")
@click.option(
    "--collection",
    "-c",
    default=None,
    help="Collection to search (default: from config).",
)
@click.option(
    "--backend",
    "-b",
    default=None,
    type=click.Choice(["ollama", "claude", "openai"]),
    help="LLM backend override.",
)
@click.option(
    "--top-k",
    "-k",
    default=None,
    type=int,
    help="Number of chunks to retrieve.",
)
@click.option(
    "--mode",
    "-m",
    default="rfp",
    type=click.Choice(["rfp", "general"]),
    help="Prompt mode: 'rfp' for proposals, 'general' for Q&A.",
)
@click.option("--verbose", "-v", is_flag=True, help="Show retrieval details.")
@click.pass_context
def query(
    ctx: click.Context,
    question: str,
    collection: str | None,
    backend: str | None,
    top_k: int | None,
    mode: str,
    verbose: bool,
) -> None:
    """Query ingested documents and generate a response."""
    config = ctx.obj["config"]

    console.print()
    console.print("[bold blue]RFP RAG Assistant — Query[/bold blue]")
    console.print()

    retriever = Retriever(config, backend_override=backend)
    console.print(f"[dim]Backend: {retriever.llm.backend_name}[/dim]")

    response = retriever.query(
        question=question,
        collection_name=collection,
        top_k=top_k,
        mode=mode,
        verbose=verbose,
    )

    display_response(response)


# ---------------------------------------------------------------------------
# Collections command group
# ---------------------------------------------------------------------------


@cli.group()
def collections() -> None:
    """Manage document collections."""
    pass


@collections.command("list")
@click.pass_context
def collections_list(ctx: click.Context) -> None:
    """List all collections and their document counts."""
    config = ctx.obj["config"]

    console.print()
    cols = list_collections(config.vectorstore)

    if not cols:
        console.print("[yellow]No collections found.[/yellow]")
        return

    table = Table(title="Collections")
    table.add_column("Name", style="bold")
    table.add_column("Chunks", justify="right")

    for col in cols:
        table.add_row(col["name"], str(col["count"]))

    console.print(table)


@collections.command("info")
@click.argument("name")
@click.pass_context
def collections_info(ctx: click.Context, name: str) -> None:
    """Show details about a specific collection."""
    config = ctx.obj["config"]

    info = collection_info(config.vectorstore, name)

    if not info:
        console.print(f"[red]Collection '{name}' not found.[/red]")
        return

    console.print()
    console.print(f"[bold]Collection:[/bold] {info['name']}")
    console.print(f"[bold]Total Chunks:[/bold] {info['total_chunks']}")
    console.print(f"[bold]Source Files:[/bold]")
    for f in info["source_files"]:
        console.print(f"  • {f}")


@collections.command("delete")
@click.argument("name")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation.")
@click.pass_context
def collections_delete(ctx: click.Context, name: str, yes: bool) -> None:
    """Delete a collection and all its data."""
    config = ctx.obj["config"]

    if not yes:
        click.confirm(
            f"Delete collection '{name}' and all its data?", abort=True
        )

    if delete_collection(config.vectorstore, name):
        console.print(f"[green]Collection '{name}' deleted.[/green]")
    else:
        console.print(f"[red]Failed to delete collection '{name}'.[/red]")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
