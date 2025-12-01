"""Database: PostgreSQL connection via SSH tunnel, models, and operations."""

from .connection import get_connection, DatabaseConnection
from .models import init_database, reset_database
from .trades import (
    record_trade,
    get_trades,
    get_open_positions,
    close_position,
    get_position_by_ticker,
    Trade,
    Position,
)
from .statistics import (
    get_portfolio_summary,
    get_trade_statistics,
    get_daily_performance,
    record_daily_snapshot,
    PortfolioSummary,
    TradeStatistics,
)
from .paper_trading import (
    execute_buy_signal,
    execute_sell_signal,
    execute_signals,
    update_positions_value,
)

__all__ = [
    # Connection
    "get_connection",
    "DatabaseConnection",
    # Models
    "init_database",
    "reset_database",
    # Trades
    "record_trade",
    "get_trades",
    "get_open_positions",
    "close_position",
    "get_position_by_ticker",
    "Trade",
    "Position",
    # Statistics
    "get_portfolio_summary",
    "get_trade_statistics",
    "get_daily_performance",
    "record_daily_snapshot",
    "PortfolioSummary",
    "TradeStatistics",
    # Paper Trading
    "execute_buy_signal",
    "execute_sell_signal",
    "execute_signals",
    "update_positions_value",
]
