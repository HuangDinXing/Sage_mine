from uuid import UUID

from pydantic import BaseModel


class RPCContext(BaseModel):
    client_id: UUID
    user_id: UUID
