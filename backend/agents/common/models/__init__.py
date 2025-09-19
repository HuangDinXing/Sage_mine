from agents.common.models.large_model import LargeModel
from agents.common.models.medium_model import MediumModel
from agents.common.models.small_model import SmallModel

AgentModel = LargeModel | MediumModel | SmallModel

__all__ = [
    "AgentModel",
    "LargeModel",
    "MediumModel",
    "SmallModel",
]
