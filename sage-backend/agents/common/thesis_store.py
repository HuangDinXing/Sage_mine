from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from langgraph.store.base import BaseStore

from schemas.thesis.thesis import ThesisResponse

THESIS_NAMESPACE: tuple[str, ...] = ("thesis",)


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
    await put_thesis(store, thesis)
    try:
        yield
    finally:
        await delete_thesis(store, thesis.id)
