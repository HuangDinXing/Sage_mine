import logging
from abc import ABC

from config.config import Config, get_config


class BaseService(ABC):
    def __init__(self):
        self.config: Config = get_config()

        logging.getLogger("uvicorn").propagate = True

        self.logger = logging.getLogger("uvicorn")
