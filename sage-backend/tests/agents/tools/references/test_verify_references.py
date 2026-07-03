from typing import Any

from agents.tools.references.verify_references import (
    _ALL_CLEAN_MSG,
    _ERR_NO_REFERENCES,
    _ERR_NOTHING_PARSED,
    _ERR_TOO_MANY_REFERENCES,
    _MAX_ISSUE_CHARS,
    _MAX_LISTED_PROBLEMS,
    _MAX_REFERENCES,
    _NOT_FOUND_DETAIL,
    _TIMEOUT_NOTE,
    _UNTITLED_LABEL,
    ReferenceEntry,
    _build_bibtex,
    _format_issue,
    _render_reference,
    _render_report,
    verify_references,
)

# =============================================================================
# Test Constants
# =============================================================================

VERIFIED_REF: dict[str, Any] = {"status": "verified", "title": "A Fine Paper"}
UNVERIFIED_REF: dict[str, Any] = {"status": "unverified", "title": "Ghost Paper"}
ERROR_REF: dict[str, Any] = {
    "status": "verified",
    "title": "Wrong Authors Paper",
    "errors": [{"error_type": "author", "error_details": "author mismatch"}],
}

FULL_ENTRY = ReferenceEntry(
    title="Attention is all you need",
    authors=["Vaswani, Ashish", "Shazeer, Noam"],
    year=2017,
    venue="Advances in Neural Information Processing Systems",
    doi="10.5555/3295222",
    arxiv_id="1706.03762",
    url="https://arxiv.org/abs/1706.03762",
)


# =============================================================================
# Tests
# =============================================================================


class TestBuildBibtex:
    def test_renders_all_fields(self) -> None:
        result = _build_bibtex([FULL_ENTRY])

        assert result.startswith("@misc{ref1,")
        assert "  title = {Attention is all you need}," in result
        assert "  author = {Vaswani, Ashish and Shazeer, Noam}," in result
        assert "  year = {2017}," in result
        assert (
            "  journal = {Advances in Neural Information Processing Systems}," in result
        )
        assert "  doi = {10.5555/3295222}," in result
        assert "  eprint = {1706.03762}," in result
        assert "  url = {https://arxiv.org/abs/1706.03762}," in result

    def test_arxiv_prefix_is_stripped(self) -> None:
        entry = ReferenceEntry(title="T", arxiv_id="arXiv: 2305.15334")

        result = _build_bibtex([entry])

        assert "  eprint = {2305.15334}," in result

    def test_omits_empty_fields(self) -> None:
        result = _build_bibtex([ReferenceEntry(title="Only Title")])

        assert "author" not in result
        assert "year" not in result
        assert "journal" not in result
        assert "doi" not in result
        assert "eprint" not in result
        assert "url" not in result

    def test_entries_are_numbered_sequentially(self) -> None:
        entries = [ReferenceEntry(title=f"Paper {i}") for i in range(3)]

        result = _build_bibtex(entries)

        assert "@misc{ref1," in result
        assert "@misc{ref2," in result
        assert "@misc{ref3," in result

    def test_braces_and_newlines_are_stripped_from_values(self) -> None:
        entry = ReferenceEntry(title="Brace {Attack}\nwith wrap")

        result = _build_bibtex([entry])

        assert "  title = {Brace Attack with wrap}," in result


class TestFormatIssue:
    def test_renders_type_and_details(self) -> None:
        issue = {"error_type": "author", "error_details": "mismatch"}

        assert _format_issue(issue) == "author: mismatch"

    def test_warning_fields_are_supported(self) -> None:
        issue = {"warning_type": "year", "warning_details": "2019 vs 2020"}

        assert _format_issue(issue) == "year: 2019 vs 2020"

    def test_missing_details_falls_back_to_type_only(self) -> None:
        assert _format_issue({"error_type": "doi"}) == "doi"

    def test_unknown_shape_falls_back_to_generic_label(self) -> None:
        assert _format_issue({}) == "issue"

    def test_long_details_are_truncated(self) -> None:
        issue = {"error_type": "url", "error_details": "x" * (_MAX_ISSUE_CHARS * 2)}

        result = _format_issue(issue)

        assert len(result) == _MAX_ISSUE_CHARS + len("...")
        assert result.endswith("...")


class TestRenderReference:
    def test_clean_verified_reference_returns_none(self) -> None:
        assert _render_reference(VERIFIED_REF, 1) is None

    def test_suggestion_status_without_issues_is_clean(self) -> None:
        assert _render_reference({"status": "suggestion", "title": "T"}, 1) is None

    def test_unverified_reference_reports_not_found(self) -> None:
        result = _render_reference(UNVERIFIED_REF, 3)

        assert result is not None
        assert result.startswith('3. "Ghost Paper" [unverified]')
        assert _NOT_FOUND_DETAIL in result

    def test_errors_are_listed_even_when_status_verified(self) -> None:
        result = _render_reference(ERROR_REF, 1)

        assert result is not None
        assert "author: author mismatch" in result

    def test_missing_title_uses_untitled_label(self) -> None:
        result = _render_reference({"status": "unverified"}, 2)

        assert result is not None
        assert _UNTITLED_LABEL in result


class TestRenderReport:
    def test_all_clean_message(self) -> None:
        check = {"status": "completed", "results": [VERIFIED_REF], "total_refs": 1}

        assert _render_report(check) == _ALL_CLEAN_MSG.format(total=1)

    def test_counts_problems_and_clean_references(self) -> None:
        check = {
            "status": "completed",
            "results": [VERIFIED_REF, UNVERIFIED_REF, ERROR_REF],
            "total_refs": 3,
        }

        result = _render_report(check)

        assert "Checked 3 references: 2 with issues, 1 clean." in result
        assert "Ghost Paper" in result
        assert "Wrong Authors Paper" in result

    def test_empty_results_reported_as_parse_failure(self) -> None:
        assert _render_report({"status": "completed"}) == _ERR_NOTHING_PARSED

    def test_empty_results_on_timeout_keeps_note(self) -> None:
        result = _render_report({}, timed_out=True)

        assert result.startswith(_TIMEOUT_NOTE)
        assert result != _ERR_NOTHING_PARSED

    def test_timed_out_report_is_prefixed_with_note(self) -> None:
        check = {"results": [UNVERIFIED_REF]}

        result = _render_report(check, timed_out=True)

        assert result.startswith(_TIMEOUT_NOTE)

    def test_problem_list_is_truncated(self) -> None:
        problems = [dict(UNVERIFIED_REF) for _ in range(_MAX_LISTED_PROBLEMS + 5)]
        check = {"results": problems}

        result = _render_report(check)

        assert "+5 more problematic references" in result


class TestVerifyReferencesGuards:
    async def test_untitled_references_return_guard_message(self) -> None:
        result = await verify_references.ainvoke(
            {"references": [{"title": "  "}, {"title": ""}]},
        )

        assert result == _ERR_NO_REFERENCES

    async def test_too_many_references_returns_guard_message(self) -> None:
        references = [{"title": f"Ref {i}"} for i in range(_MAX_REFERENCES + 1)]

        result = await verify_references.ainvoke({"references": references})

        assert result == _ERR_TOO_MANY_REFERENCES.format(
            count=_MAX_REFERENCES + 1,
            limit=_MAX_REFERENCES,
        )
