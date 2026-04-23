from typing import Annotated

from fastapi import Depends

from core.uow import UnitOfWork
from dependencies.database import DbSession


def get_uow(session: DbSession) -> UnitOfWork:
    return UnitOfWork(session)


UoW = Annotated[UnitOfWork, Depends(get_uow)]
