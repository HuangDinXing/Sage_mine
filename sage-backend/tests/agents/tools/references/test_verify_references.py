from typing import Any

from agents.tools.references.verify_references import (
    _ALL_CLEAN_MSG,
    _ERR_NO_REFERENCES,
    _ERR_NOTHING_PARSED,
    _ERR_TOO_MANY_REFERENCES,
    _FULL_COVERAGE_NOTE,
    _MAX_ISSUE_CHARS,
    _MAX_LISTED_PROBLEMS,
    _MAX_REFERENCES,
    _NOT_FOUND_DETAIL,
    _PROBLEMS_FOOTER,
    _TIMEOUT_NOTE,
    _UNTITLED_LABEL,
    ReferenceEntry,
    _build_bibtex,
    _fetch_web_verdict,
    _format_issue,
    _merged_results,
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

        result = _render_report(check)

        assert result.startswith(_ALL_CLEAN_MSG.format(total=1))
        assert "Verified clean (1):" in result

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
        assert "Verified clean (1):" in result
        assert '"A Fine Paper"' in result

    def test_clean_entries_carry_their_confirming_source(self) -> None:
        ref = {
            "status": "verified",
            "title": "A Fine Paper",
            "matched_database": "Semantic Scholar",
        }
        check = {"results": [ref, dict(ERROR_REF)], "total_refs": 2}

        result = _render_report(check)

        assert '1. "A Fine Paper" — found in Semantic Scholar' in result

    def test_refchecker_web_fallback_source_is_spelled_out(self) -> None:
        ref = {
            "status": "verified",
            "title": "Gemini 3 Flash",
            "matched_database": "Web Page",
        }
        check = {"results": [ref], "total_refs": 1}

        result = _render_report(check)

        assert "web page fetched, content matches the entry" in result

    def test_web_resource_clean_detail_is_used_verbatim(self) -> None:
        detail = "web page fetched (HTTP 200); the page mentions the cited title"
        ref = {
            "index": 1,
            "title": "Next.js documentation",
            "status": "verified",
            "matched_database": "Web page",
            "clean_detail": detail,
        }
        check = {"results": [ref], "total_refs": 1}

        assert detail in _render_report(check)

    def test_footer_appears_when_unverified_is_nested_in_errors(self) -> None:
        # MAMORX shape: overall status "error" because a URL issue was added,
        # with the not-found signal only inside error_type.
        ref = {
            "status": "error",
            "title": "Ghost Paper",
            "errors": [
                {
                    "error_type": "unverified",
                    "error_details": "Paper not found by any checker",
                },
            ],
        }
        check = {"results": [ref], "total_refs": 1}

        assert _PROBLEMS_FOOTER in _render_report(check)

    def test_footer_absent_for_pure_metadata_mismatches(self) -> None:
        check = {"results": [dict(ERROR_REF)], "total_refs": 1}

        assert _PROBLEMS_FOOTER not in _render_report(check)

    def test_full_coverage_note_closes_the_report(self) -> None:
        check = {"results": [VERIFIED_REF], "total_refs": 1}

        assert _render_report(check).endswith(_FULL_COVERAGE_NOTE)

    def test_full_coverage_note_suppressed_on_timeout(self) -> None:
        check = {"results": [VERIFIED_REF]}

        assert _FULL_COVERAGE_NOTE not in _render_report(check, timed_out=True)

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


class _FakeStreamResponse:
    def __init__(self, status_code: int, body: bytes = b"") -> None:
        self.status_code = status_code
        self._body = body

    async def aiter_bytes(self) -> Any:
        yield self._body


class _FakeStreamClient:
    """Stands in for httpx.AsyncClient.stream()'s async context manager."""

    def __init__(
        self,
        response: _FakeStreamResponse | None = None,
        exc: Exception | None = None,
    ) -> None:
        self._response = response
        self._exc = exc

    def stream(self, _method: str, _url: str, **_kwargs: Any) -> "_FakeStreamClient":
        return self

    async def __aenter__(self) -> _FakeStreamResponse:
        if self._exc is not None:
            raise self._exc
        assert self._response is not None
        return self._response

    async def __aexit__(self, *exc_info: object) -> bool:
        return False


_WEB_ENTRY = ReferenceEntry(
    title="Next.js documentation",
    web_resource=True,
    url="https://nextjs.org/docs",
)


class TestWebResourceVerdict:
    async def test_live_page_mentioning_title_is_clean(self) -> None:
        client = _FakeStreamClient(
            _FakeStreamResponse(200, b"<title>Docs | Next.js documentation</title>"),
        )
        position = 7

        result = await _fetch_web_verdict(client, position, _WEB_ENTRY)  # type: ignore[arg-type]

        assert result["status"] == "verified"
        assert result["index"] == position
        assert "the page mentions the cited title" in result["clean_detail"]

    async def test_live_page_without_title_match_is_still_clean(self) -> None:
        client = _FakeStreamClient(_FakeStreamResponse(200, b"<html>loading</html>"))

        result = await _fetch_web_verdict(client, 1, _WEB_ENTRY)  # type: ignore[arg-type]

        assert result["status"] == "verified"
        assert "the link is live" in result["clean_detail"]

    async def test_http_error_reports_a_dead_link(self) -> None:
        client = _FakeStreamClient(_FakeStreamResponse(404))

        result = await _fetch_web_verdict(client, 1, _WEB_ENTRY)  # type: ignore[arg-type]

        assert result["status"] == "error"
        details = result["errors"][0]["error_details"]
        assert "HTTP 404" in details
        assert "dead or moved" in details

    async def test_connection_failure_is_not_ruled_a_dead_link(self) -> None:
        client = _FakeStreamClient(exc=ConnectionError("boom"))

        result = await _fetch_web_verdict(client, 1, _WEB_ENTRY)  # type: ignore[arg-type]

        assert result["status"] == "unverified"
        assert "not proof of a dead link" in result["errors"][0]["error_details"]

    async def test_missing_url_gets_an_explicit_verdict(self) -> None:
        entry = ReferenceEntry(title="Ghost site", web_resource=True)

        result = await _fetch_web_verdict(_FakeStreamClient(), 1, entry)  # type: ignore[arg-type]

        assert result["status"] == "unverified"
        assert "prints no URL" in result["errors"][0]["error_details"]


class TestMergedResults:
    def test_academic_indices_are_remapped_around_web_entries(self) -> None:
        # Bibliography order: [1] academic, [2] web, [3] academic — refchecker
        # only ever saw the two academic entries as its 1 and 2.
        check_results = [
            {"index": 1, "title": "A"},
            {"index": 2, "title": "C"},
        ]
        web_results = [{"index": 2, "title": "B", "status": "verified"}]

        merged = _merged_results(check_results, [1, 3], web_results)

        assert [ref["index"] for ref in merged] == [1, 2, 3]
        assert [ref["title"] for ref in merged] == ["A", "B", "C"]

    def test_results_without_index_fall_back_to_submission_order(self) -> None:
        merged = _merged_results([{"title": "A"}, {"title": "C"}], [1, 3], [])

        assert [ref["index"] for ref in merged] == [1, 3]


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
