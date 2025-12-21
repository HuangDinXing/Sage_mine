from dataclasses import dataclass
from uuid import UUID

from agents.common.notification import Notification
from models.thesis.thesis import Thesis
from utils.thesis_vector import ThesisVector


@dataclass
class AgentContext:
    client_id: UUID
    user_id: UUID
    api_key: str
    thesis: Thesis
    thesis_vector: ThesisVector
    notification: Notification
