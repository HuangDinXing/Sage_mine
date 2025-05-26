from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from models.base import Thesis as PydanticThesis
from models.base import ThesisCreate, ThesisUpdate
from services.thesis_service import ThesisService

router = APIRouter(prefix="/theses", tags=["thesis"])


async def get_thesis_service_from_state(request: Request) -> ThesisService:
    service = getattr(request.app.state, "thesis_service", None)
    if service is None:
        raise RuntimeError("ThesisService not initialized during application startup")
    return service


@router.post("/", response_model=PydanticThesis, status_code=201)
async def create_thesis(
    thesis_data: ThesisCreate,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Creates a new thesis."""
    try:
        thesis = await thesis_service.create_thesis(db_session, thesis_data)
        return thesis
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error creating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=List[PydanticThesis])
async def get_theses(
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves all theses."""
    try:
        theses = await thesis_service.get_all_theses(db_session)
        return theses
    except Exception as e:
        print(f"Error getting theses: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{thesis_id}", response_model=PydanticThesis)
async def get_thesis(
    thesis_id: UUID,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves a specific thesis by ID."""
    try:
        thesis = await thesis_service.get_thesis_by_id(thesis_id, db_session)
        if thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return thesis
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error getting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{thesis_id}", response_model=PydanticThesis)
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdate,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Updates a thesis."""
    try:
        updated_thesis = await thesis_service.update_thesis(
            thesis_id, thesis_data, db_session
        )
        if updated_thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return updated_thesis
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error updating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{thesis_id}", status_code=204)
async def delete_thesis(
    thesis_id: UUID,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Deletes a thesis."""
    try:
        deleted = await thesis_service.delete_thesis(thesis_id, db_session)
        if not deleted:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return None
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error deleting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))
