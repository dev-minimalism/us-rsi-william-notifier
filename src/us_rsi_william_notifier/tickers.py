"""Ticker list management."""

import json
from pathlib import Path

from .config import TICKERS_FILE, DATA_DIR
from .logger import logger

DEFAULT_TICKERS = [
    "NVDA", "MSFT", "AAPL", "AMZN", "GOOGL",
    "META", "AVGO", "BRK.B", "TSLA", "TSM",
    "JPM", "WMT", "LLY", "ORCL", "V",
    "NFLX", "MA", "XOM", "COST", "JNJ",
    "HD", "PG", "SAP", "PLTR", "BAC",
    "ABBV", "ASML", "NVO", "KO", "GE",
    "PM", "CSCO", "UNH", "BABA", "CVX",
    "IBM", "TMUS", "WFC", "AMD", "CRM",
    "NVS", "ABT", "MS", "TM", "AZN",
    "AXP", "LIN", "HSBC", "MCD", "DIS",
]


def load_tickers() -> list[str]:
    """Load ticker list from file."""
    if TICKERS_FILE.exists():
        try:
            with open(TICKERS_FILE, "r") as f:
                tickers = json.load(f)
            logger.info(f"Loaded {len(tickers)} tickers from file")
            return tickers
        except Exception as e:
            logger.error(f"Error loading tickers file: {e}")
            return DEFAULT_TICKERS.copy()
    else:
        save_tickers(DEFAULT_TICKERS)
        logger.info(f"Created new tickers file with {len(DEFAULT_TICKERS)} default tickers")
        return DEFAULT_TICKERS.copy()


def save_tickers(tickers: list[str]) -> bool:
    """Save ticker list to file."""
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(TICKERS_FILE, "w") as f:
            json.dump(tickers, f, indent=2)
        logger.info(f"Saved {len(tickers)} tickers to file")
        return True
    except Exception as e:
        logger.error(f"Error saving tickers file: {e}")
        return False


def add_ticker(ticker: str) -> tuple[bool, str]:
    """Add a ticker to the list.

    Returns:
        Tuple of (success, message)
    """
    ticker = ticker.upper()
    tickers = load_tickers()

    if ticker in tickers:
        return False, f"{ticker} is already in the list"

    # Validate ticker
    try:
        from yahooquery import Ticker as YQTicker
        test = YQTicker(ticker)
        data = test.history(period="5d", interval="1d")
        if data.empty:
            return False, f"{ticker} is not a valid ticker"
    except Exception as e:
        return False, f"Error validating {ticker}: {e}"

    tickers.append(ticker)
    if save_tickers(tickers):
        return True, f"Successfully added {ticker}. Total: {len(tickers)}"
    return False, "Failed to save tickers"


def remove_ticker(ticker: str) -> tuple[bool, str]:
    """Remove a ticker from the list.

    Returns:
        Tuple of (success, message)
    """
    ticker = ticker.upper()
    tickers = load_tickers()

    if ticker not in tickers:
        return False, f"{ticker} is not in the list"

    tickers.remove(ticker)
    if save_tickers(tickers):
        return True, f"Successfully removed {ticker}. Total: {len(tickers)}"
    return False, "Failed to save tickers"


def search_tickers(keyword: str) -> list[str]:
    """Search for tickers matching keyword."""
    keyword = keyword.upper()
    tickers = load_tickers()
    return [t for t in tickers if keyword in t]
