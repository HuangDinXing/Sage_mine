from dataclasses import dataclass
from uuid import UUID

from schemas.user.user_config import UserConfigResponse


@dataclass
class AgentContext:
    thesis_id: UUID
    user_config: UserConfigResponse
