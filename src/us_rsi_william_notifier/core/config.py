"""Configuration management."""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (4 levels up from this file)
_project_root = Path(__file__).parent.parent.parent.parent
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

# SSH Tunnel settings
SSH_HOST = os.getenv("SSH_HOST")
SSH_PORT = int(os.getenv("SSH_PORT", "22"))
SSH_USER = os.getenv("SSH_USER")
SSH_KEY_PATH = os.path.expanduser(os.getenv("SSH_KEY_PATH", "~/.ssh/id_rsa"))

# Database settings
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "us_rsi_william_notifier_db")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# Paper Trading settings
PAPER_TRADING_INITIAL_CASH = float(os.getenv("PAPER_TRADING_INITIAL_CASH", "100000"))
