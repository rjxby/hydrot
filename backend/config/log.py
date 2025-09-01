import logging
import sys

def setup_logging(level=logging.INFO):
    """Setup global logging configuration."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] [%(name)s] %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
        ],
    )
