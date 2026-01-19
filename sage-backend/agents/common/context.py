from dataclasses import dataclass
from uuid import UUID

from models.thesis.thesis import ThesisResponse
from models.user.user_config import UserConfigResponse


@dataclass
class AgentContext:
    client_id: UUID | None
    thesis: ThesisResponse
    user_config: UserConfigResponse
