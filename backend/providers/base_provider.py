import logging

class BaseProvider:
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.logger.info("%s initialized", name)
