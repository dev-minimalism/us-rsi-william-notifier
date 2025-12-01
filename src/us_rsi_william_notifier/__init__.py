"""US Stock RSI-Williams %R Notifier.

A Python package that monitors US stocks using technical indicators
(RSI and Williams %R) and sends buy/sell signals via Telegram.
"""

__version__ = "1.0.0"
__author__ = "Developer"

from .indicators import calculate_rsi, calculate_williams_r, generate_signals
from .scanner import scan_stocks, Signal, ScanResult
from .tickers import load_tickers, save_tickers, add_ticker, remove_ticker
from .market import get_market_status, MarketStatus
from .telegram import send_message

__all__ = [
    # Indicators
    "calculate_rsi",
    "calculate_williams_r",
    "generate_signals",
    # Scanner
    "scan_stocks",
    "Signal",
    "ScanResult",
    # Tickers
    "load_tickers",
    "save_tickers",
    "add_ticker",
    "remove_ticker",
    # Market
    "get_market_status",
    "MarketStatus",
    # Telegram
    "send_message",
]
