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


def _et_al_result(
    author_count: int,
    *,
    index: int = 1,
    status: str = "error",
    with_enrichment: bool = True,
    warnings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "index": index,
        "title": "Some Paper",
        "status": status,
        "errors": [
            {
                "error_type": "author",
                "error_details": f"Author count mismatch: 1 cited vs {author_count} correct",
            },
        ],
        "warnings": warnings or [],
        "matched_database": "Semantic Scholar",
    }
    if with_enrichment:
        result["enrichment"] = {
            "authors": [{"name": f"Author {i}"} for i in range(author_count)],
        }
    return result


_ET_AL_ENTRY = ReferenceEntry(title="Some Paper", authors=["A. First"], et_al=True)


class TestEtAlRule:
    def test_six_or_fewer_authors_is_a_violation(self) -> None:
        result = _render_reference(_et_al_result(6), 1, [_ET_AL_ENTRY])

        assert result is not None
        assert "6 authors" in result
        assert "six or fewer" in result
        # The raw, spurious count mismatch is replaced, not duplicated.
        assert "Author count mismatch" not in result

    def test_more_than_six_authors_suppresses_the_noise(self) -> None:
        result = _render_reference(_et_al_result(12), 1, [_ET_AL_ENTRY])

        assert result is None

    def test_other_issues_survive_suppression(self) -> None:
        warnings = [{"error_type": "year", "error_details": "2024 vs 2023"}]
        result = _render_reference(
            _et_al_result(12, warnings=warnings), 1, [_ET_AL_ENTRY]
        )

        assert result is not None
        assert "year: 2024 vs 2023" in result
        assert "Author count mismatch" not in result

    def test_flag_unset_keeps_refchecker_author_error(self) -> None:
        entry = ReferenceEntry(title="Some Paper", authors=["A. First"], et_al=False)

        result = _render_reference(_et_al_result(5), 1, [entry])

        assert result is not None
        assert "Author count mismatch" in result

    def test_count_falls_back_to_error_text_without_enrichment(self) -> None:
        result = _render_reference(
            _et_al_result(4, with_enrichment=False), 1, [_ET_AL_ENTRY]
        )

        assert result is not None
        assert "4 authors" in result

    def test_unverified_entry_is_not_judged(self) -> None:
        ref = {"index": 1, "title": "Ghost Paper", "status": "unverified"}

        result = _render_reference(ref, 1, [_ET_AL_ENTRY])

        assert result is not None
        assert "six or fewer" not in result
        assert _NOT_FOUND_DETAIL in result

    def test_entry_is_matched_by_result_index(self) -> None:
        entries = [
            ReferenceEntry(title="Big", et_al=True),
            ReferenceEntry(title="Small", et_al=True),
        ]
        results = [_et_al_result(12, index=1), _et_al_result(5, index=2)]
        check = {"status": "completed", "results": results, "total_refs": 2}

        report = _render_report(check, entries)

        assert "Checked 2 references: 1 with issues, 1 clean." in report
        assert "six or fewer" in report

    def test_suppressed_entries_are_reported_as_checked(self) -> None:
        entries = [
            ReferenceEntry(title="Big", et_al=True),
            ReferenceEntry(title="Bigger", et_al=True),
            ReferenceEntry(title="Small", et_al=True),
        ]
        results = [
            _et_al_result(12, index=1),
            _et_al_result(8, index=2),
            _et_al_result(5, index=3),
        ]
        check = {"status": "completed", "results": results, "total_refs": 3}

        report = _render_report(check, entries)

        assert "2 entries flagged et_al have more than six authors" in report
        assert "do not re-judge them from memory" in report

    def test_unjudged_et_al_entries_are_reported_as_unknown(self) -> None:
        entries = [ReferenceEntry(title="Ghost Paper", et_al=True)]
        results = [{"index": 1, "title": "Ghost Paper", "status": "unverified"}]
        check = {"status": "completed", "results": results, "total_refs": 1}

        report = _render_report(check, entries)

        assert "1 entries flagged et_al could not be judged" in report
        assert "do not guess" in report

    def test_valid_note_appears_even_when_all_entries_are_clean(self) -> None:
        entries = [ReferenceEntry(title="Big", et_al=True)]
        result = _et_al_result(12, index=1)
        result["status"] = "verified"
        result["errors"] = [
            {"error_type": "author", "error_details": "1 cited vs 12 correct"},
        ]
        check = {"status": "completed", "results": [result], "total_refs": 1}

        report = _render_report(check, entries)

        assert report.startswith(_ALL_CLEAN_MSG.format(total=1))
        assert "more than six authors" in report

    def test_no_notes_without_et_al_flags(self) -> None:
        entries = [ReferenceEntry(title="Wrong Authors Paper")]
        check = {
            "status": "completed",
            "results": [dict(ERROR_REF, index=1)],
            "total_refs": 1,
        }

        report = _render_report(check, entries)

        assert "flagged et_al" not in report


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
