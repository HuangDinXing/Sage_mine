from pathlib import Path

import pymupdf
import pytest

from agents.tools.pdf.search_pdf_text import (
    _ERR_NO_QUERIES,
    _NO_MATCH_FOOTER,
    _search_pdf_text_impl,
)


@pytest.fixture
def pdf_path(tmp_path: Path) -> Path:
    path = tmp_path / "thesis.pdf"
    with pymupdf.open() as doc:
        page1 = doc.new_page(width=595, height=842)
        page1.insert_text((72, 100), "Deep Learning Methods")
        page1.insert_text((72, 200), "shared phrase")
        page2 = doc.new_page(width=595, height=842)
        page2.insert_text((72, 150), "Experimental Results")
        page2.insert_text((72, 250), "shared phrase")
        doc.save(path)
    return path


class TestSearchPdfTextImpl:
    def test_finds_phrase_with_page_and_bbox(self, pdf_path: Path) -> None:
        result = _search_pdf_text_impl(pdf_path, ["Experimental Results"])

        assert "'Experimental Results': p2 bbox=(" in result

    def test_matching_is_case_insensitive(self, pdf_path: Path) -> None:
        result = _search_pdf_text_impl(pdf_path, ["deep learning methods"])

        assert "p1 bbox=(" in result

    def test_batched_queries_each_get_a_line(self, pdf_path: Path) -> None:
        queries = ["Deep Learning Methods", "Experimental Results"]

        result = _search_pdf_text_impl(pdf_path, queries)

        lines = result.split("\n")
        assert len(lines) == len(queries)
        assert lines[0].startswith("'Deep Learning Methods': p1")
        assert lines[1].startswith("'Experimental Results': p2")

    def test_phrase_on_multiple_pages_reports_all_matches(
        self,
        pdf_path: Path,
    ) -> None:
        result = _search_pdf_text_impl(pdf_path, ["shared phrase"])

        assert "p1 bbox=(" in result
        assert "p2 bbox=(" in result

    def test_no_match_appends_retry_footer(self, pdf_path: Path) -> None:
        result = _search_pdf_text_impl(pdf_path, ["nonexistent phrase"])

        assert "'nonexistent phrase': no matches" in result
        assert _NO_MATCH_FOOTER in result

    def test_all_matched_omits_retry_footer(self, pdf_path: Path) -> None:
        result = _search_pdf_text_impl(pdf_path, ["Deep Learning Methods"])

        assert _NO_MATCH_FOOTER not in result

    def test_short_query_is_skipped_not_searched(self, pdf_path: Path) -> None:
        result = _search_pdf_text_impl(pdf_path, ["D"])

        assert "skipped" in result

    def test_empty_query_list_is_an_error(self, pdf_path: Path) -> None:
        assert _search_pdf_text_impl(pdf_path, []) == _ERR_NO_QUERIES

    def test_too_many_queries_is_an_error(self, pdf_path: Path) -> None:
        result = _search_pdf_text_impl(pdf_path, [f"query {i}" for i in range(51)])

        assert result.startswith("Error:")
        assert "51" in result
