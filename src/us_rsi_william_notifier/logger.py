"""Logging configuration."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from .config import LOG_DIR, LOG_FILE


def setup_logger() -> logging.Logger:
    """Configure and return the application logger."""
    # Ensure log directory exists
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    log_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5
    )

    console_handler = logging.StreamHandler()

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    log_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger = logging.getLogger("stock_notifier")
    logger.setLevel(logging.INFO)
    logger.addHandler(log_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()
