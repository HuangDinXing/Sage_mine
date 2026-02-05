from dataclasses import dataclass

from models.thesis.thesis import ThesisResponse
from models.user.user_config import UserConfigResponse


@dataclass
class AgentContext:
    thesis: ThesisResponse
    user_config: UserConfigResponse
