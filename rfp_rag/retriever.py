"""
RAG retriever — orchestrates the full retrieval-augmented generation pipeline.

This module ties together embedding, vector search, prompt construction,
and LLM generation into a clean, single-call interface. It's the core
of the application: query in, grounded response out.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from .config import AppConfig
from .embeddings import embed_query
from .llm import create_llm
from .llm.base import BaseLLM, LLMResponse
from .prompts import build_query_prompt, get_system_prompt
from .vectorstore import SearchResult, search

console = Console()


@dataclass
class RAGResponse:
    """Full RAG response including generated text and source attribution."""

    text: str
    sources: list[SearchResult]
    model: str
    backend: str
    usage: Optional[dict] = None

    def format_sources(self) -> str:
        """Format source attributions for display."""
        if not self.sources:
            return "No sources retrieved."

        lines = []
        for i, src in enumerate(self.sources, 1):
            lines.append(
                f"  {i}. {src.format_attribution()} "
                f"(similarity: {src.similarity_score:.2f})"
            )
        return "\n".join(lines)


class Retriever:
    """
    RAG pipeline orchestrator.

    Encapsulates the full retrieve-then-generate workflow:
    1. Embed the query
    2. Search the vector store for relevant chunks
    3. Assemble context and prompt
    4. Generate response via selected LLM backend
    """

    def __init__(
        self,
        config: AppConfig,
        backend_override: Optional[str] = None,
    ):
        self.config = config
        self.llm: BaseLLM = create_llm(config, backend_override)

    def query(
        self,
        question: str,
        collection_name: Optional[str] = None,
        top_k: Optional[int] = None,
        mode: str = "rfp",
        verbose: bool = False,
    ) -> RAGResponse:
        """
        Execute a full RAG query.

        Args:
            question: Natural language question to answer.
            collection_name: Vector store collection to search.
            top_k: Number of chunks to retrieve (overrides config).
            mode: Prompt mode — "rfp" for proposal writing, "general" for Q&A.
            verbose: If True, print intermediate steps.

        Returns:
            RAGResponse with generated text and source attribution.
        """
        k = top_k or self.config.retrieval.top_k
        collection = collection_name or self.config.vectorstore.default_collection

        # Step 1: Embed the query
        if verbose:
            console.print("[dim]Embedding query...[/dim]")

        query_embedding = embed_query(question, self.config.embedding)

        # Step 2: Retrieve relevant chunks
        if verbose:
            console.print(f"[dim]Searching collection '{collection}' (top {k})...[/dim]")

        results = search(
            query_embedding=query_embedding,
            config=self.config.vectorstore,
            collection_name=collection,
            top_k=k,
            similarity_threshold=self.config.retrieval.similarity_threshold,
        )

        if not results:
            return RAGResponse(
                text=(
                    "No relevant documents found for this query. "
                    "Try ingesting more documents or adjusting your question."
                ),
                sources=[],
                model=self.llm.backend_name,
                backend=self.config.backend,
            )

        if verbose:
            console.print(f"[dim]Retrieved {len(results)} relevant chunks[/dim]")
            for r in results:
                console.print(
                    f"[dim]  → {r.format_attribution()} "
                    f"(score: {r.similarity_score:.2f})[/dim]"
                )

        # Step 3: Build prompt with retrieved context
        system_prompt = get_system_prompt(mode)
        user_prompt = build_query_prompt(question, results, mode)

        if verbose:
            console.print(f"[dim]Generating response via {self.llm.backend_name}...[/dim]")

        # Step 4: Generate response
        llm_response: LLMResponse = self.llm.generate(user_prompt, system_prompt)

        return RAGResponse(
            text=llm_response.text,
            sources=results,
            model=llm_response.model,
            backend=llm_response.backend,
            usage=llm_response.usage,
        )


def display_response(response: RAGResponse) -> None:
    """Pretty-print a RAG response with source attribution."""
    # Main response
    console.print()
    console.print(Panel(Markdown(response.text), title="Response", border_style="green"))

    # Source attribution
    console.print()
    console.print("[bold]Sources:[/bold]")
    console.print(response.format_sources())

    # Model info
    console.print()
    console.print(f"[dim]Model: {response.model} | Backend: {response.backend}[/dim]")

    if response.usage:
        tokens_in = response.usage.get("prompt_tokens", "?")
        tokens_out = response.usage.get("completion_tokens", "?")
        console.print(f"[dim]Tokens: {tokens_in} in / {tokens_out} out[/dim]")
