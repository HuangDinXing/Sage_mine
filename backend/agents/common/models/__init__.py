from agents.common.models.large_model import LargeModel
from agents.common.models.medium_model import MediumModel
from agents.common.models.small_model import SmallModel
from agents.common.models.summarization_model import SummarizationModel

AgentModel = LargeModel | MediumModel | SmallModel | SummarizationModel

__all__ = [
    "AgentModel",
    "LargeModel",
    "MediumModel",
    "SmallModel",
    "SummarizationModel",
]
