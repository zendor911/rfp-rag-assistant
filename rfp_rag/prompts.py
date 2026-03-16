"""
Prompt templates for RFP response generation.

These prompts are designed from experience writing federal proposals.
They instruct the LLM to produce compliant, specific, source-grounded
responses rather than generic marketing language — which is the #1
reason proposals lose points in technical evaluations.
"""

from __future__ import annotations

from .vectorstore import SearchResult

# ---------------------------------------------------------------------------
# System prompts
# ---------------------------------------------------------------------------

SYSTEM_PROMPT_RFP = """You are an expert technical proposal writer specializing in federal \
government RFP, RFQ, and RFI responses. Your role is to draft compelling, compliant \
proposal sections grounded in the source material provided.

Follow these principles:

1. COMPLIANCE FIRST — Address every element of the question. Federal evaluators score \
against stated criteria. Missing a requirement is worse than a weak answer.

2. BE SPECIFIC — Use concrete details from the source documents: product names, \
configuration details, past performance references, and technical specifications. \
Avoid vague claims like "industry-leading" or "best-in-class" without evidence.

3. CITE YOUR SOURCES — Reference which source documents informed your response. \
If the provided context doesn't contain enough information to answer confidently, \
say so explicitly rather than fabricating details.

4. STRUCTURE FOR EVALUATORS — Use clear headings, short paragraphs, and direct language. \
Evaluators read dozens of proposals; make yours easy to score.

5. DIFFERENTIATE — When the source material describes unique capabilities, highlight \
what sets this solution apart from competitors. Focus on risk reduction, proven \
experience, and technical depth.

6. MATCH THE TONE — Federal proposals are professional but not stiff. Write with \
authority and clarity. Avoid marketing fluff."""

SYSTEM_PROMPT_GENERAL = """You are a knowledgeable assistant helping answer questions \
based on the provided source documents. Ground your answers in the source material \
and cite which documents you're drawing from. If the sources don't contain enough \
information, say so honestly."""

# ---------------------------------------------------------------------------
# User prompt construction
# ---------------------------------------------------------------------------


def build_query_prompt(
    query: str,
    results: list[SearchResult],
    mode: str = "rfp",
) -> str:
    """
    Construct the full user prompt with retrieved context.

    Assembles the retrieved document chunks into a structured context
    block, then frames the user's question with clear instructions.
    """
    # Format retrieved chunks with attribution
    context_blocks = []
    for i, result in enumerate(results, 1):
        attribution = result.format_attribution()
        context_blocks.append(
            f"--- Source {i} {attribution} (relevance: {result.similarity_score:.2f}) ---\n"
            f"{result.text}\n"
        )

    context = "\n".join(context_blocks)

    if mode == "rfp":
        return (
            f"## Retrieved Context\n\n"
            f"The following excerpts were retrieved from our document library based on "
            f"relevance to the query. Use these as the primary basis for your response.\n\n"
            f"{context}\n"
            f"## Task\n\n"
            f"Using the source material above, draft a response to the following:\n\n"
            f"{query}\n\n"
            f"Requirements:\n"
            f"- Ground every claim in the source material\n"
            f"- Note which sources support each key point\n"
            f"- Flag any gaps where the sources don't fully address the question\n"
            f"- Write in a tone appropriate for a federal proposal submission"
        )
    else:
        return (
            f"## Retrieved Context\n\n"
            f"{context}\n"
            f"## Question\n\n"
            f"{query}\n\n"
            f"Answer based on the source material above. Cite which sources inform "
            f"your response and note if the sources don't fully cover the question."
        )


def get_system_prompt(mode: str = "rfp") -> str:
    """Return the appropriate system prompt for the given mode."""
    if mode == "rfp":
        return SYSTEM_PROMPT_RFP
    return SYSTEM_PROMPT_GENERAL
