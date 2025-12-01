"""Configuration management."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (5 levels up from this file)
_project_root = Path(__file__).parent.parent.parent.parent.parent
load_dotenv(_project_root / ".env")

# Telegram configuration
TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

# Data directory
DATA_DIR = _project_root / "data"
TICKERS_FILE = DATA_DIR / "tickers.json"

# Log directory
LOG_DIR = _project_root / "log"
LOG_FILE = LOG_DIR / "stock_notifier.log"

# Output directory
OUTPUT_DIR = _project_root / "output"

# Monitoring settings
CHECK_INTERVAL = 1800  # 30 minutes
HEARTBEAT_INTERVAL = 6  # Every 6 hours (in 30-min cycles)
BATCH_SIZE = 10
BATCH_DELAY = 3  # seconds between batches

# Indicator settings
INDICATOR_PERIOD = 14
BUY_WILLIAMS_THRESHOLD = -80
SELL_WILLIAMS_THRESHOLD = -20
BUY_RSI_THRESHOLD = 30
SELL_RSI_THRESHOLD = 70
