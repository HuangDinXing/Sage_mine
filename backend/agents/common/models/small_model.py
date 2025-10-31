from langchain_google_genai import ChatGoogleGenerativeAI

from utils import Config


class SmallModel(ChatGoogleGenerativeAI):
    def __init__(self, config: Config):
        super().__init__(
            temperature=0,
            model=config.small_llm_model,
            api_key=config.api_key,
        )
