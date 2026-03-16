"""
Tests for prompt template construction.

Validates that prompts are assembled correctly with context,
attribution, and mode-appropriate instructions.
"""

from __future__ import annotations

from rfp_rag.prompts import build_query_prompt, get_system_prompt
from rfp_rag.vectorstore import SearchResult


class TestPromptConstruction:
    """Tests for prompt assembly."""

    def _make_result(self, text: str = "Sample chunk", source: str = "doc.pdf",
                     chunk_index: int = 0, page: int = 1, score: float = 0.85) -> SearchResult:
        return SearchResult(
            text=text, source_file=source, chunk_index=chunk_index,
            page_number=page, similarity_score=score,
        )

    def test_rfp_prompt_includes_context(self):
        results = [self._make_result("Our CAC/PIV integration supports FIPS 201.")]
        prompt = build_query_prompt("How do we handle CAC auth?", results, mode="rfp")

        assert "CAC/PIV integration supports FIPS 201" in prompt
        assert "doc.pdf" in prompt

    def test_rfp_prompt_includes_compliance_language(self):
        results = [self._make_result()]
        prompt = build_query_prompt("Test question", results, mode="rfp")

        assert "federal proposal" in prompt.lower()
        assert "sources" in prompt.lower()

    def test_general_prompt_differs_from_rfp(self):
        results = [self._make_result()]
        rfp_prompt = build_query_prompt("Question", results, mode="rfp")
        general_prompt = build_query_prompt("Question", results, mode="general")

        assert rfp_prompt != general_prompt
        assert "federal proposal" not in general_prompt.lower()

    def test_multiple_sources_included(self):
        results = [
            self._make_result("First source.", source="a.pdf", chunk_index=0),
            self._make_result("Second source.", source="b.docx", chunk_index=1),
        ]
        prompt = build_query_prompt("Multi-source question", results)

        assert "Source 1" in prompt
        assert "Source 2" in prompt
        assert "a.pdf" in prompt
        assert "b.docx" in prompt

    def test_similarity_scores_included(self):
        results = [self._make_result(score=0.92)]
        prompt = build_query_prompt("Test", results)

        assert "0.92" in prompt

    def test_system_prompt_rfp_mode(self):
        prompt = get_system_prompt("rfp")
        assert "proposal" in prompt.lower()
        assert "compliance" in prompt.lower()

    def test_system_prompt_general_mode(self):
        prompt = get_system_prompt("general")
        assert "source documents" in prompt.lower()
