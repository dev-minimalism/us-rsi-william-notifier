"""Logging configuration."""

import logging
from logging.handlers import TimedRotatingFileHandler

from .config import LOG_DIR, LOG_FILE


def setup_logger() -> logging.Logger:
    """Configure and return the application logger."""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # 날짜별 로그 파일 (자정에 rotate, 30일 보관)
    log_handler = TimedRotatingFileHandler(
        LOG_FILE,
        when="midnight",
        interval=1,
        backupCount=30,
        encoding="utf-8",
    )
    log_handler.suffix = "%Y%m%d"  # stock_notifier.log.20251201

    console_handler = logging.StreamHandler()

    formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    log_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger = logging.getLogger("us_rsi_william_notifier")
    logger.setLevel(logging.INFO)
    logger.addHandler(log_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()
