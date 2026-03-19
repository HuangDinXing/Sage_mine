from typing import Annotated

from fastapi import Depends

from dependencies.database import DbSession
from uow import UnitOfWork


def get_uow(session: DbSession) -> UnitOfWork:
    return UnitOfWork(session)


UoW = Annotated[UnitOfWork, Depends(get_uow)]
