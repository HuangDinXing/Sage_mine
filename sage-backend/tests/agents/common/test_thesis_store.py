"""Tests for the refcounted thesis store scope.

Chat turns and review runs overlap on the same thesis; the store key must
survive until the last scope exits (chat dispatching a review, the user
chatting while a background review runs).
"""

import datetime
from contextlib import AsyncExitStack
from uuid import uuid4

import pytest
from langgraph.store.memory import InMemoryStore

from agents.common.thesis_store import get_thesis, thesis_scope
from schemas.thesis.settings import ThesisSettingsResponse
from schemas.thesis.thesis import ThesisResponse


def _make_thesis() -> ThesisResponse:
    now = datetime.datetime.now(datetime.UTC)
    thesis_id = uuid4()
    return ThesisResponse(
        id=thesis_id,
        title="Test Thesis",
        content="# Content",
        created_at=now,
        updated_at=now,
        thesis_settings=ThesisSettingsResponse(
            id=uuid4(),
            thesis_id=thesis_id,
            created_at=now,
            updated_at=now,
        ),
    )


class TestThesisScope:
    async def test_single_scope_puts_and_deletes(self) -> None:
        store = InMemoryStore()
        thesis = _make_thesis()

        async with thesis_scope(store, thesis):
            assert (await get_thesis(store, thesis.id)).id == thesis.id

        with pytest.raises(LookupError):
            await get_thesis(store, thesis.id)

    async def test_inner_scope_exit_keeps_thesis_for_outer(self) -> None:
        """Chat turn dispatches a review: the inner scope's exit must not
        delete the thesis the outer chat turn is still using."""
        store = InMemoryStore()
        thesis = _make_thesis()

        async with thesis_scope(store, thesis):
            async with thesis_scope(store, thesis):
                pass
            assert (await get_thesis(store, thesis.id)).id == thesis.id

        with pytest.raises(LookupError):
            await get_thesis(store, thesis.id)

    async def test_interleaved_scopes_delete_only_after_last_exit(self) -> None:
        """Background review outlives the chat turn that ran alongside it."""
        store = InMemoryStore()
        thesis = _make_thesis()

        async with AsyncExitStack() as review:
            await review.enter_async_context(thesis_scope(store, thesis))

            async with thesis_scope(store, thesis):
                pass
            # The chat turn exited; the review still needs the thesis.
            assert (await get_thesis(store, thesis.id)).id == thesis.id

        with pytest.raises(LookupError):
            await get_thesis(store, thesis.id)

    async def test_independent_theses_do_not_interfere(self) -> None:
        store = InMemoryStore()
        thesis_a = _make_thesis()
        thesis_b = _make_thesis()

        async with thesis_scope(store, thesis_a):
            async with thesis_scope(store, thesis_b):
                pass
            with pytest.raises(LookupError):
                await get_thesis(store, thesis_b.id)
            assert (await get_thesis(store, thesis_a.id)).id == thesis_a.id
