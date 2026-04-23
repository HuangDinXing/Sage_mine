from dataclasses import dataclass

from schemas.thesis.thesis import ThesisResponse
from schemas.user.user_config import UserConfigResponse


@dataclass
class AgentContext:
    thesis: ThesisResponse
    user_config: UserConfigResponse
