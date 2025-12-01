"""US Stock RSI-Williams %R Notifier.

A Python package that monitors US stocks using technical indicators
(RSI and Williams %R) and sends buy/sell signals via Telegram.

Example:
    >>> from us_rsi_william_notifier import calculate_rsi, get_market_status
    >>> is_open, info, status = get_market_status()
    >>> print(f"Market: {status}")
"""

__version__ = "1.0.0"
__author__ = "Developer"

# Core
from .core import (
    logger,
    get_market_status,
    MarketStatus,
    get_status_emoji,
)

# Analysis
from .analysis import (
    calculate_rsi,
    calculate_williams_r,
    generate_signals,
    scan_stocks,
    Signal,
    ScanResult,
    format_signal_message,
    run_backtest,
    save_backtest_results,
)

# Data
from .data import (
    load_tickers,
    save_tickers,
    add_ticker,
    remove_ticker,
    search_tickers,
    DEFAULT_TICKERS,
)

# Notification
from .notification import send_message

__all__ = [
    # Version
    "__version__",
    # Core
    "logger",
    "get_market_status",
    "MarketStatus",
    "get_status_emoji",
    # Analysis
    "calculate_rsi",
    "calculate_williams_r",
    "generate_signals",
    "scan_stocks",
    "Signal",
    "ScanResult",
    "format_signal_message",
    "run_backtest",
    "save_backtest_results",
    # Data
    "load_tickers",
    "save_tickers",
    "add_ticker",
    "remove_ticker",
    "search_tickers",
    "DEFAULT_TICKERS",
    # Notification
    "send_message",
]
