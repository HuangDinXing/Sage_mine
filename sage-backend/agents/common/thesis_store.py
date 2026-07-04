import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from langgraph.store.base import BaseStore

from schemas.thesis.thesis import ThesisResponse

THESIS_NAMESPACE: tuple[str, ...] = ("thesis",)

# Chat turns and review runs on the same thesis overlap (a review dispatched
# from chat outlives the turn; the user keeps chatting while it runs), and
# every scope writes to the same store key. Refcount the key so only the
# last scope to exit deletes it; process-local state matches the store,
# which is an in-process singleton (see ApplicationContainer.thesis_store).
_refcounts: dict[UUID, int] = {}
_refcounts_lock = asyncio.Lock()


async def put_thesis(store: BaseStore, thesis: ThesisResponse) -> None:
    await store.aput(THESIS_NAMESPACE, str(thesis.id), thesis.model_dump(mode="json"))


async def get_thesis(store: BaseStore, thesis_id: UUID) -> ThesisResponse:
    item = await store.aget(THESIS_NAMESPACE, str(thesis_id))
    if item is None:
        msg = f"Thesis {thesis_id} not found in store"
        raise LookupError(msg)
    return ThesisResponse.model_validate(item.value)


async def delete_thesis(store: BaseStore, thesis_id: UUID) -> None:
    await store.adelete(THESIS_NAMESPACE, str(thesis_id))


@asynccontextmanager
async def thesis_scope(
    store: BaseStore,
    thesis: ThesisResponse,
) -> AsyncIterator[None]:
    # Store writes happen under the lock so a concurrent scope's delete
    # cannot land between this scope's refcount bump and its put.
    async with _refcounts_lock:
        _refcounts[thesis.id] = _refcounts.get(thesis.id, 0) + 1
        await put_thesis(store, thesis)
    try:
        yield
    finally:
        async with _refcounts_lock:
            remaining = _refcounts[thesis.id] - 1
            if remaining > 0:
                _refcounts[thesis.id] = remaining
            else:
                del _refcounts[thesis.id]
                await delete_thesis(store, thesis.id)
