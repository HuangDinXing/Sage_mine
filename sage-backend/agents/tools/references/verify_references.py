"""Verify bibliography entries against scholarly databases via refchecker.

The refchecker service (ghcr.io/markrussinovich/refchecker) runs as a sibling
compose service. We submit the references to its job API (`POST /api/check`)
and poll `GET /api/history/{check_id}` until the check finishes. That API is
the web UI's internal API with no stability guarantee, so every response
field is read defensively and the image tag must stay pinned in compose.

The service runs without an LLM key, and its LLM-free plain-text parsing is
unreliable (bracket-numbered bibliographies get misdetected as biblatex and
fatally rejected). Its BibTeX parser is fully deterministic, so the tool
takes structured entries — the reviewing agent has already read the
bibliography — and renders them as BibTeX for submission.
"""

from __future__ import annotations

import asyncio
import re
from typing import TYPE_CHECKING, Any

from dependency_injector.wiring import Provide, inject
from langchain.tools import tool
from pydantic import BaseModel, Field

from core.containers import ApplicationContainer

if TYPE_CHECKING:
    import httpx

    from utils.config import Config

VERIFY_REFERENCES_DESC = """\
Verifies bibliography entries against scholarly databases (CrossRef, OpenAlex, Semantic Scholar, DBLP, ACL Anthology) and reports entries that could not be found or whose metadata (authors, year, venue, DOI) conflicts with database records. Pass EVERY entry of the bibliography in ONE call, copying each field exactly as printed in the thesis — do not translate, paraphrase, or fix typos; the point is to check what the thesis actually cites. Set `et_al` on any entry whose author list is shortened with "et al." so the IEEE all-authors rule can be checked. Verification can take minutes for a long bibliography; issue the call once.\
"""

_MAX_REFERENCES = 200
_POLL_INTERVAL_SECONDS = 5.0
# Every entry is checked against several databases; allow up to 15 minutes
# before reporting whatever partial results accumulated.
_MAX_POLLS = 180
_MAX_ISSUE_CHARS = 300
_MAX_LISTED_PROBLEMS = 60

_IN_PROGRESS_STATUS = "in_progress"
_COMPLETED_STATUS = "completed"
# Statuses refchecker uses when the paper itself was not found in any database.
# "error" is deliberately excluded: it marks a *found* paper with metadata
# problems, not a missing one.
_NOT_FOUND_STATUSES = frozenset({"unverified", "not_found"})
_FOUND_STATUSES = frozenset({"verified", "suggestion"})
# IEEE style: six or fewer authors must all be named; only more than six may be
# abbreviated with "et al.".
_IEEE_ET_AL_MAX = 6

_HEADER_TMPL = "Checked {total} references: {problems} with issues, {clean} clean."
_ALL_CLEAN_MSG = "All {total} references were verified against the databases."
_SKIPPED_UNTITLED_TMPL = "Note: skipped {count} entries with an empty title."
_UNTITLED_LABEL = "(unparsed reference)"
_NOT_FOUND_DETAIL = "not found in any of the checked databases"
_ET_AL_ISSUE_TMPL = (
    "author: the entry abbreviates its author list with 'et al.', but the "
    "source has only {count} authors — IEEE style names every author when "
    "there are six or fewer, so all {count} must be listed."
)
# Every et_al-flagged entry must get an explicit outcome: silence reads as
# "still unchecked" to the agent, which then fills the gap from memory.
_ET_AL_VALID_NOTE_TMPL = (
    "Note: {count} entries flagged et_al have more than six authors; their "
    "'et al.' abbreviation is correct IEEE usage. Already checked — do not "
    "re-judge them from memory."
)
_ET_AL_UNJUDGED_NOTE_TMPL = (
    "Note: {count} entries flagged et_al could not be judged because the "
    "source was not found in the databases; their author counts are unknown — "
    "do not guess them."
)
_TRUNCATED_TMPL = "... (+{count} more problematic references not shown)"
_PROBLEMS_FOOTER = (
    "Note: an unverified entry is a signal, not proof of fabrication — books, "
    "standards, and non-English sources (e.g. Chinese-language theses) are "
    "often absent from these databases. Weigh the reported details before "
    "raising an issue; a failed URL fetch reported here is the evidence for "
    "a dead link — do not override it from memory."
)
_TIMEOUT_NOTE = (
    "Note: verification timed out; the report below covers only the "
    "references processed so far. Do not resubmit; note the unchecked "
    "remainder in your report."
)
_NO_RESULTS_YET_MSG = "No references were processed before the timeout."
_ERR_NO_REFERENCES = "Error: references must contain at least one titled entry."
_ERR_TOO_MANY_REFERENCES = (
    "Error: {count} references exceeds the limit of {limit} per call."
)
_ERR_NOTHING_PARSED = (
    "Error: the verification service could not parse any references from the "
    "submitted entries."
)
_ERR_CHECK_FAILED = "Error: reference check ended with status '{status}'."
_ERR_SERVICE_TMPL = "Error: failed to verify references: {error}"


class ReferenceEntry(BaseModel):
    title: str = Field(description="Title exactly as printed in the entry")
    authors: list[str] = Field(
        default_factory=list,
        description=(
            "Author names exactly as printed, one string per author; keep "
            "organization names as a single string and omit 'et al.'"
        ),
    )
    et_al: bool = Field(
        default=False,
        description=(
            "True if the entry shortens its author list with 'et al.' (or "
            "等/等人). List only the names actually printed in `authors`; the "
            "tool applies the IEEE rule that six or fewer authors must all be "
            "named."
        ),
    )
    year: int | None = Field(default=None, description="Publication year")
    venue: str | None = Field(
        default=None,
        description="Journal, conference, or publisher exactly as printed",
    )
    doi: str | None = Field(default=None, description="DOI if the entry lists one")
    arxiv_id: str | None = Field(
        default=None,
        description="arXiv identifier if the entry cites one (e.g. 2305.15334)",
    )
    url: str | None = Field(
        default=None,
        description=(
            "URL exactly as printed, if the entry lists one; web/software/"
            "dataset references are verified by fetching this URL"
        ),
    )


class VerifyReferencesArgs(BaseModel):
    references: list[ReferenceEntry] = Field(
        ...,
        description="Every entry of the bibliography, in the order printed",
    )


def _bibtex_value(value: str) -> str:
    # The service's BibTeX parser is regex-based with brace-counted entry
    # boundaries: keep values on one line and drop braces.
    return re.sub(r"[{}]", "", " ".join(value.split()))


def _build_bibtex(references: list[ReferenceEntry]) -> str:
    entries = []
    for index, ref in enumerate(references, start=1):
        fields = {
            "title": ref.title,
            "author": " and ".join(a.strip() for a in ref.authors if a.strip()),
            "year": str(ref.year) if ref.year else "",
            "journal": ref.venue or "",
            # theses often print DOIs in URL form; the databases match bare ids
            "doi": re.sub(r"(?i)^https?://(dx\.)?doi\.org/", "", ref.doi or ""),
            # refchecker reads bare arXiv ids from the eprint field
            "eprint": re.sub(r"(?i)^arxiv:\s*", "", ref.arxiv_id or ""),
            "url": ref.url or "",
        }
        lines = [f"@misc{{ref{index},"]
        lines += [
            f"  {name} = {{{_bibtex_value(value)}}},"
            for name, value in fields.items()
            if value.strip()
        ]
        lines.append("}")
        entries.append("\n".join(lines))
    return "\n\n".join(entries)


def _issue_type(issue: dict[str, Any]) -> str:
    return issue.get("error_type") or issue.get("warning_type") or "issue"


def _format_issue(issue: dict[str, Any]) -> str:
    issue_type = _issue_type(issue)
    details = issue.get("error_details") or issue.get("warning_details") or ""
    text = f"{issue_type}: {details}" if details else str(issue_type)
    if len(text) > _MAX_ISSUE_CHARS:
        text = text[:_MAX_ISSUE_CHARS] + "..."
    return text


def _entry_for(
    ref: dict[str, Any],
    entries: list[ReferenceEntry] | None,
) -> ReferenceEntry | None:
    """Map a result back to its submitted entry via refchecker's 1-based index."""
    if not entries:
        return None
    idx = ref.get("index")
    if isinstance(idx, int) and 1 <= idx <= len(entries):
        return entries[idx - 1]
    return None


def _actual_author_count(ref: dict[str, Any]) -> int | None:
    """The source's true author count, from structured metadata if present."""
    enrichment = ref.get("enrichment") or {}
    authors = enrichment.get("authors")
    if isinstance(authors, list) and authors:
        return len(authors)
    # Fallback: refchecker prints "N cited vs M correct" in the author error.
    for issue in ref.get("errors") or []:
        if _issue_type(issue) == "author":
            match = re.search(r"vs\s+(\d+)\s+correct", str(issue.get("error_details") or ""))
            if match:
                return int(match.group(1))
    return None


def _render_reference(
    ref: dict[str, Any],
    index: int,
    entries: list[ReferenceEntry] | None = None,
) -> str | None:
    """Render one problematic reference, or None if it verified cleanly."""
    errors = list(ref.get("errors") or [])
    warnings = list(ref.get("warnings") or [])
    status = str(ref.get("status") or "")

    # Deterministic IEEE et al. check: refchecker only ever sees the pre-"et al."
    # names, so its author-count comparison is spurious for these entries. When
    # we know the true count, replace that noise with a definite verdict — a
    # violation for six or fewer authors, silence (legitimate abbreviation) for
    # more.
    et_al_issue: str | None = None
    entry = _entry_for(ref, entries)
    if entry is not None and entry.et_al:
        count = _actual_author_count(ref)
        if count is not None:
            errors = [e for e in errors if _issue_type(e) != "author"]
            warnings = [w for w in warnings if _issue_type(w) != "author"]
            if count <= _IEEE_ET_AL_MAX:
                et_al_issue = _ET_AL_ISSUE_TMPL.format(count=count)

    found = (
        status in _FOUND_STATUSES
        or bool(ref.get("enrichment"))
        or bool(ref.get("matched_database"))
    )
    has_issues = bool(errors or warnings) or et_al_issue is not None
    if not has_issues and found:
        return None

    title = ref.get("title") or ref.get("verified_title")
    label = f'"{title}"' if title else _UNTITLED_LABEL
    lines = [f"{index}. {label} [{status or 'issue'}]"]
    if et_al_issue is not None:
        lines.append(f"   - {et_al_issue}")
    lines += [f"   - {_format_issue(issue)}" for issue in [*errors, *warnings]]
    if not has_issues:
        lines.append(f"   - {_NOT_FOUND_DETAIL}")
    return "\n".join(lines)


def _et_al_notes(
    results: list[dict[str, Any]],
    entries: list[ReferenceEntry] | None,
) -> list[str]:
    """Spell out the fate of et_al-flagged entries that got no verdict."""
    valid = unjudged = 0
    for ref in results:
        entry = _entry_for(ref, entries)
        if entry is None or not entry.et_al:
            continue
        count = _actual_author_count(ref)
        if count is None:
            unjudged += 1
        elif count > _IEEE_ET_AL_MAX:
            valid += 1
    notes = []
    if valid:
        notes.append(_ET_AL_VALID_NOTE_TMPL.format(count=valid))
    if unjudged:
        notes.append(_ET_AL_UNJUDGED_NOTE_TMPL.format(count=unjudged))
    return notes


def _render_report(
    check: dict[str, Any],
    entries: list[ReferenceEntry] | None = None,
    *,
    timed_out: bool = False,
) -> str:
    results = check.get("results") or []
    if not results:
        if timed_out:
            return f"{_TIMEOUT_NOTE}\n{_NO_RESULTS_YET_MSG}"
        return _ERR_NOTHING_PARSED

    problems = [
        rendered
        for index, ref in enumerate(results, start=1)
        if (rendered := _render_reference(ref, index, entries)) is not None
    ]

    # On timeout, total_refs counts submitted entries, not processed ones;
    # reporting it would claim coverage the check never reached.
    total = (
        len(results) if timed_out else (check.get("total_refs") or len(results))
    )
    lines = [_TIMEOUT_NOTE] if timed_out else []
    if not problems:
        lines.append(_ALL_CLEAN_MSG.format(total=total))
        lines += _et_al_notes(results, entries)
        return "\n".join(lines)

    lines.append(
        _HEADER_TMPL.format(
            total=total,
            problems=len(problems),
            clean=len(results) - len(problems),
        ),
    )
    lines += problems[:_MAX_LISTED_PROBLEMS]
    if len(problems) > _MAX_LISTED_PROBLEMS:
        lines.append(
            _TRUNCATED_TMPL.format(count=len(problems) - _MAX_LISTED_PROBLEMS),
        )
    lines += _et_al_notes(results, entries)
    # The fabrication caveat only concerns entries the databases lack; a
    # report of pure metadata mismatches should not carry it.
    if any(str(ref.get("status") or "") in _NOT_FOUND_STATUSES for ref in results):
        lines.append(_PROBLEMS_FOOTER)
    return "\n".join(lines)


async def _run_check(
    client: httpx.AsyncClient,
    base_url: str,
    entries: list[ReferenceEntry],
) -> str:
    response = await client.post(
        f"{base_url}/api/check",
        data={
            "source_type": "text",
            "source_text": _build_bibtex(entries),
            "use_llm": "false",
        },
    )
    response.raise_for_status()
    check_id = response.json()["check_id"]

    check: dict[str, Any] = {}
    for _ in range(_MAX_POLLS):
        await asyncio.sleep(_POLL_INTERVAL_SECONDS)
        response = await client.get(f"{base_url}/api/history/{check_id}")
        response.raise_for_status()
        check = response.json()
        if check.get("status") != _IN_PROGRESS_STATUS:
            break
    else:
        return _render_report(check, entries, timed_out=True)

    if check.get("status") != _COMPLETED_STATUS:
        return _ERR_CHECK_FAILED.format(status=check.get("status"))
    return _render_report(check, entries)


@inject
async def _verify_references_impl(
    references: list[ReferenceEntry],
    http_client: httpx.AsyncClient = Provide[ApplicationContainer.http_client],
    config: Config = Provide[ApplicationContainer.config],
) -> str:
    return await _run_check(
        http_client,
        config.refchecker_url.rstrip("/"),
        references,
    )


@tool(description=VERIFY_REFERENCES_DESC, args_schema=VerifyReferencesArgs)
async def verify_references(references: list[ReferenceEntry]) -> str:
    titled = [ref for ref in references if ref.title.strip()]
    if not titled:
        return _ERR_NO_REFERENCES
    if len(titled) > _MAX_REFERENCES:
        return _ERR_TOO_MANY_REFERENCES.format(
            count=len(titled),
            limit=_MAX_REFERENCES,
        )

    skipped = len(references) - len(titled)
    try:
        report = await _verify_references_impl(titled)
    except Exception as e:
        return _ERR_SERVICE_TMPL.format(error=e)
    if skipped:
        return f"{_SKIPPED_UNTITLED_TMPL.format(count=skipped)}\n{report}"
    return report
