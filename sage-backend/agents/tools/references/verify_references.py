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

Entries flagged `web_resource` never reach refchecker: scholarly title search
on website names produces collision matches ("FastAPI" resolves to an
unrelated paper), and once a database "finds" such a match refchecker's own
web-page fallback never runs. The tool fetches their URL directly instead.

Report contract: every submitted entry gets an explicit verdict — problems in
detail, clean entries one line each with the confirming source. Silence about
an entry reads as "unchecked" to the reviewing agent, which then fills the
gap from parametric memory (observed: fabricated author lists and invented
dead links for entries the check had actually cleared).
"""

from __future__ import annotations

import asyncio
import re
from http import HTTPStatus
from typing import TYPE_CHECKING, Any

from dependency_injector.wiring import Provide, inject
from langchain.tools import tool
from pydantic import BaseModel, Field

from core.containers import ApplicationContainer

if TYPE_CHECKING:
    import httpx

    from utils.config import Config

VERIFY_REFERENCES_DESC = """\
Verifies every bibliography entry and returns a per-entry verdict: entries with problems are detailed first, then every clean entry is listed with the source that confirmed it. Academic entries are checked against scholarly databases (CrossRef, OpenAlex, Semantic Scholar, DBLP, ACL Anthology). Entries flagged `web_resource` (websites, online docs, software pages) skip the databases; their URL is fetched directly to confirm the link is alive. Pass EVERY entry of the bibliography in ONE call, copying each field exactly as printed in the thesis — do not translate, paraphrase, or fix typos; the point is to check what the thesis actually cites. Set `et_al` on any entry whose author list is shortened with "et al." so the IEEE all-authors rule can be checked. Verification can take minutes for a long bibliography; issue the call once and trust the returned verdicts over your own recollection.\
"""

_MAX_REFERENCES = 200
_POLL_INTERVAL_SECONDS = 5.0
# Every entry is checked against several databases; allow up to 15 minutes
# before reporting whatever partial results accumulated.
_MAX_POLLS = 180
_MAX_ISSUE_CHARS = 300
_MAX_LISTED_PROBLEMS = 60
_MAX_CLEAN_TITLE_CHARS = 80

_WEB_FETCH_TIMEOUT_SECONDS = 20.0
_WEB_FETCH_MAX_BYTES = 256 * 1024
# Tokens shorter than this ("js", "of", "AI") match any page by accident.
_MIN_TITLE_TOKEN_CHARS = 3
# Some documentation hosts reject library User-Agents outright; a browser UA
# keeps the liveness verdict about the URL, not about our client string.
_WEB_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)

_IN_PROGRESS_STATUS = "in_progress"
_COMPLETED_STATUS = "completed"
# Statuses refchecker uses when the paper itself was not found in any database.
# "error" is deliberately excluded: it marks a *found* paper with metadata
# problems, not a missing one. A not-found paper can still surface under
# status "error" (extra URL issue appended), so issue types are checked too.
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
_CLEAN_HEADER_TMPL = "Verified clean ({count}):"
_CLEAN_FALLBACK_SOURCE = "verified"
_CLEAN_DB_SOURCE_TMPL = "found in {database}"
# refchecker's own web fallback (it fires when every database comes up empty
# for an entry that has a URL) — distinct from this tool's web_resource check.
_CLEAN_WEB_PAGE_SOURCE = "web page fetched, content matches the entry"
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
    "raising an issue, and trust the per-entry URL verdicts as reported — do "
    "not override them from memory."
)
_FULL_COVERAGE_NOTE = (
    "Note: every submitted entry appears above with its verdict; nothing was "
    "left unchecked. Do not re-judge any entry from memory."
)
_TIMEOUT_NOTE = (
    "Note: verification timed out; the report below covers only the "
    "references processed so far. Do not resubmit; note the unchecked "
    "remainder in your report."
)
_NO_RESULTS_YET_MSG = "No references were processed before the timeout."

_WEB_SOURCE = "Web page"
_WEB_LIVE_MATCH_DETAIL_TMPL = (
    "web page fetched (HTTP {status}); the page mentions the cited title"
)
_WEB_LIVE_DETAIL_TMPL = (
    "web page fetched (HTTP {status}); the link is live, though the cited "
    "title was not found in the page text (possibly script-rendered)"
)
_WEB_DEAD_TMPL = "HTTP {status} when fetching {url} — the link appears dead or moved"
_WEB_FETCH_FAILED_TMPL = (
    "could not fetch {url} ({reason}) — the site may block automated access; "
    "unreachable here is not proof of a dead link"
)
_WEB_NO_URL_DETAIL = (
    "cited as a web resource but the entry prints no URL; nothing could be "
    "fetched"
)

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
    web_resource: bool = Field(
        default=False,
        description=(
            "True if the entry cites a website, online documentation, or "
            "software page — typically an access date plus URL with no "
            "journal, conference, or DOI. These skip the scholarly databases; "
            "the tool fetches `url` directly and reports whether the link is "
            "alive."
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
    """Map a result back to its submitted entry via its 1-based index."""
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


def _render_clean_line(ref: dict[str, Any], index: int) -> str:
    title = str(ref.get("title") or ref.get("verified_title") or "")
    if len(title) > _MAX_CLEAN_TITLE_CHARS:
        title = title[:_MAX_CLEAN_TITLE_CHARS] + "..."
    label = f'"{title}"' if title else _UNTITLED_LABEL

    source = str(ref.get("clean_detail") or "")
    if not source:
        database = str(ref.get("matched_database") or "").strip()
        if database.lower().replace(" ", "") == "webpage":
            source = _CLEAN_WEB_PAGE_SOURCE
        elif database:
            source = _CLEAN_DB_SOURCE_TMPL.format(database=database)
        else:
            source = _CLEAN_FALLBACK_SOURCE
    return f"{index}. {label} — {source}"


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


def _signals_not_found(ref: dict[str, Any]) -> bool:
    if str(ref.get("status") or "") in _NOT_FOUND_STATUSES:
        return True
    return any(
        _issue_type(issue) == "unverified" for issue in ref.get("errors") or []
    )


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

    problems: list[str] = []
    clean: list[str] = []
    for fallback_index, ref in enumerate(results, start=1):
        idx = ref.get("index")
        index = idx if isinstance(idx, int) and idx > 0 else fallback_index
        rendered = _render_reference(ref, index, entries)
        if rendered is None:
            clean.append(_render_clean_line(ref, index))
        else:
            problems.append(rendered)

    # On timeout, total_refs counts submitted entries, not processed ones;
    # reporting it would claim coverage the check never reached.
    total = (
        len(results) if timed_out else (check.get("total_refs") or len(results))
    )
    lines = [_TIMEOUT_NOTE] if timed_out else []
    if not problems:
        lines.append(_ALL_CLEAN_MSG.format(total=total))
    else:
        lines.append(
            _HEADER_TMPL.format(
                total=total,
                problems=len(problems),
                clean=len(clean),
            ),
        )
        lines += problems[:_MAX_LISTED_PROBLEMS]
        if len(problems) > _MAX_LISTED_PROBLEMS:
            lines.append(
                _TRUNCATED_TMPL.format(count=len(problems) - _MAX_LISTED_PROBLEMS),
            )
    if clean:
        lines.append(_CLEAN_HEADER_TMPL.format(count=len(clean)))
        lines += clean
    lines += _et_al_notes(results, entries)
    # The fabrication caveat only concerns entries the databases lack; a
    # report of pure metadata mismatches should not carry it.
    if problems and any(_signals_not_found(ref) for ref in results):
        lines.append(_PROBLEMS_FOOTER)
    if not timed_out:
        lines.append(_FULL_COVERAGE_NOTE)
    return "\n".join(lines)


def _mentions_title(page_text: str, title: str) -> bool:
    tokens = [
        t
        for t in re.findall(r"[a-z0-9]+", title.lower())
        if len(t) >= _MIN_TITLE_TOKEN_CHARS
    ]
    if not tokens:
        return False
    text = page_text.lower()
    hits = sum(token in text for token in tokens)
    return hits >= max(1, len(tokens) // 2)


async def _fetch_page(client: httpx.AsyncClient, url: str) -> tuple[int, str]:
    async with client.stream(
        "GET",
        url,
        timeout=_WEB_FETCH_TIMEOUT_SECONDS,
        follow_redirects=True,
        headers={"User-Agent": _WEB_USER_AGENT},
    ) as response:
        if response.status_code >= HTTPStatus.BAD_REQUEST:
            return response.status_code, ""
        size = 0
        chunks: list[bytes] = []
        # The URL may point at an arbitrarily large file; the title check only
        # needs the top of the page.
        async for chunk in response.aiter_bytes():
            chunks.append(chunk)
            size += len(chunk)
            if size >= _WEB_FETCH_MAX_BYTES:
                break
        return response.status_code, b"".join(chunks).decode("utf-8", "replace")


async def _fetch_web_verdict(
    client: httpx.AsyncClient,
    position: int,
    entry: ReferenceEntry,
) -> dict[str, Any]:
    """Check one web-resource entry by fetching its URL.

    Returns a refchecker-shaped result so the report renders all entries
    through one pipeline. A negative content match is never reported — pages
    behind scripts or consent walls would turn it into false mismatch noise;
    only liveness is asserted.
    """
    result: dict[str, Any] = {"index": position, "title": entry.title}
    url = (entry.url or "").strip()
    if not url:
        result["status"] = "unverified"
        result["errors"] = [
            {"error_type": "url", "error_details": _WEB_NO_URL_DETAIL},
        ]
        return result
    try:
        status_code, page_text = await _fetch_page(client, url)
    except Exception as e:
        result["status"] = "unverified"
        result["errors"] = [
            {
                "error_type": "url",
                "error_details": _WEB_FETCH_FAILED_TMPL.format(
                    url=url,
                    reason=type(e).__name__,
                ),
            },
        ]
        return result
    if status_code >= HTTPStatus.BAD_REQUEST:
        result["status"] = "error"
        result["errors"] = [
            {
                "error_type": "url",
                "error_details": _WEB_DEAD_TMPL.format(status=status_code, url=url),
            },
        ]
        return result
    detail_tmpl = (
        _WEB_LIVE_MATCH_DETAIL_TMPL
        if _mentions_title(page_text, entry.title)
        else _WEB_LIVE_DETAIL_TMPL
    )
    result["status"] = "verified"
    result["matched_database"] = _WEB_SOURCE
    result["clean_detail"] = detail_tmpl.format(status=status_code)
    return result


def _merged_results(
    check_results: list[dict[str, Any]],
    academic_positions: list[int],
    web_results: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Remap refchecker's subset indices to bibliography positions and fold in
    the web verdicts, restoring the submitted order."""
    merged = []
    for fallback, ref in enumerate(check_results, start=1):
        idx = ref.get("index")
        subset = (
            idx
            if isinstance(idx, int) and 1 <= idx <= len(academic_positions)
            else (fallback if fallback <= len(academic_positions) else None)
        )
        if subset is not None:
            merged.append({**ref, "index": academic_positions[subset - 1]})
        else:
            merged.append(ref)
    merged += web_results
    merged.sort(
        key=lambda ref: ref["index"] if isinstance(ref.get("index"), int) else 0,
    )
    return merged


async def _submit_and_poll(
    client: httpx.AsyncClient,
    base_url: str,
    entries: list[ReferenceEntry],
) -> dict[str, Any]:
    """Submit entries and poll until the check leaves in_progress.

    A payload still marked in_progress after the poll budget means timeout;
    the caller reads that from the returned status.
    """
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
    return check


@inject
async def _verify_references_impl(
    references: list[ReferenceEntry],
    http_client: httpx.AsyncClient = Provide[ApplicationContainer.http_client],
    config: Config = Provide[ApplicationContainer.config],
) -> str:
    academic = [
        (position, entry)
        for position, entry in enumerate(references, start=1)
        if not entry.web_resource
    ]
    web = [
        (position, entry)
        for position, entry in enumerate(references, start=1)
        if entry.web_resource
    ]

    web_task = asyncio.gather(
        *(_fetch_web_verdict(http_client, position, entry) for position, entry in web),
    )
    if academic:
        # return_exceptions so a refchecker failure still lets the URL fetches
        # finish instead of leaving them dangling past the tool call.
        check_result, web_result = await asyncio.gather(
            _submit_and_poll(
                http_client,
                config.refchecker_url.rstrip("/"),
                [entry for _, entry in academic],
            ),
            web_task,
            return_exceptions=True,
        )
        if isinstance(check_result, BaseException):
            raise check_result
        if isinstance(web_result, BaseException):
            raise web_result
        check, web_results = check_result, list(web_result)
    else:
        check, web_results = {"status": _COMPLETED_STATUS}, list(await web_task)

    status = check.get("status")
    timed_out = status == _IN_PROGRESS_STATUS
    if academic and not timed_out and status != _COMPLETED_STATUS:
        return _ERR_CHECK_FAILED.format(status=status)

    report_check = {
        "results": _merged_results(
            list(check.get("results") or []),
            [position for position, _ in academic],
            web_results,
        ),
        "total_refs": len(references),
    }
    return _render_report(report_check, references, timed_out=timed_out)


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
