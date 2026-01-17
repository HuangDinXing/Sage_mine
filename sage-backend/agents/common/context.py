from dataclasses import dataclass
from uuid import UUID

from agents.common.notification import Notification
from models import Language
from models.thesis.thesis import ThesisResponse
from utils.thesis_vector import ThesisVector


@dataclass
class AgentContext:
    client_id: UUID | None
    user_id: UUID
    api_key: str
    thesis: ThesisResponse
    thesis_vector: ThesisVector
    notification: Notification | None
    language: Language = Language.ZH_TW

    # Optional user-provided custom rules (raw markdown). When present, these
    # rules should be used instead of the defaults for analysis.
    custom_rules: str | None = None
