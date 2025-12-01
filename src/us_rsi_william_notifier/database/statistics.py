"""Portfolio statistics and performance metrics."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Optional
from dataclasses import dataclass

from yahooquery import Ticker

from ..core.logger import logger
from .connection import get_connection
from .trades import get_open_positions, get_account_cash


@dataclass
class PortfolioSummary:
    """Portfolio summary."""
    cash_balance: float
    positions_value: float
    total_value: float
    initial_cash: float
    total_pnl: float
    total_pnl_pct: float
    open_positions_count: int
    total_trades: int


@dataclass
class TradeStatistics:
    """Trade statistics."""
    total_trades: int
    buy_trades: int
    sell_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_profit: float
    total_loss: float
    net_pnl: float
    avg_profit: float
    avg_loss: float
    largest_profit: float
    largest_loss: float
    avg_holding_days: Optional[float]


@dataclass
class DailyPerformance:
    """Daily performance record."""
    date: date
    cash_balance: float
    positions_value: float
    total_value: float
    daily_pnl: float
    daily_pnl_pct: float


def get_current_prices(tickers: list[str]) -> dict[str, float]:
    """Get current prices for tickers."""
    if not tickers:
        return {}

    try:
        ticker_obj = Ticker(tickers)
        quotes = ticker_obj.price

        prices = {}
        for ticker in tickers:
            if ticker in quotes and isinstance(quotes[ticker], dict):
                price = quotes[ticker].get("regularMarketPrice")
                if price:
                    prices[ticker] = float(price)

        return prices
    except Exception as e:
        logger.error(f"Error fetching current prices: {e}")
        return {}


def get_portfolio_summary() -> PortfolioSummary:
    """Get current portfolio summary."""
    db = get_connection()

    # Get account info
    account = db.execute_one("SELECT initial_cash, current_cash FROM account LIMIT 1")
    if not account:
        raise ValueError("Account not initialized")

    initial_cash = float(account[0])
    cash_balance = float(account[1])

    # Get open positions
    positions = get_open_positions()

    # Get current prices and calculate positions value
    positions_value = 0.0
    if positions:
        tickers = [p.ticker for p in positions]
        prices = get_current_prices(tickers)

        for pos in positions:
            current_price = prices.get(pos.ticker, float(pos.avg_price))
            positions_value += float(pos.quantity) * current_price

    # Calculate totals
    total_value = cash_balance + positions_value
    total_pnl = total_value - initial_cash
    total_pnl_pct = (total_pnl / initial_cash) * 100 if initial_cash > 0 else 0

    # Get trade count
    result = db.execute_one("SELECT COUNT(*) FROM trades")
    total_trades = result[0] if result else 0

    return PortfolioSummary(
        cash_balance=cash_balance,
        positions_value=positions_value,
        total_value=total_value,
        initial_cash=initial_cash,
        total_pnl=total_pnl,
        total_pnl_pct=total_pnl_pct,
        open_positions_count=len(positions),
        total_trades=total_trades,
    )


def get_trade_statistics() -> TradeStatistics:
    """Get comprehensive trade statistics."""
    db = get_connection()

    # Total trades by type
    result = db.execute_one(
        """
        SELECT
            COUNT(*) as total,
            SUM(CASE WHEN trade_type = 'BUY' THEN 1 ELSE 0 END) as buys,
            SUM(CASE WHEN trade_type = 'SELL' THEN 1 ELSE 0 END) as sells
        FROM trades
        """
    )
    total_trades = result[0] or 0
    buy_trades = result[1] or 0
    sell_trades = result[2] or 0

    # Profit/Loss statistics (only from SELL trades)
    result = db.execute_one(
        """
        SELECT
            COUNT(CASE WHEN profit_loss > 0 THEN 1 END) as winners,
            COUNT(CASE WHEN profit_loss < 0 THEN 1 END) as losers,
            COALESCE(SUM(CASE WHEN profit_loss > 0 THEN profit_loss ELSE 0 END), 0) as total_profit,
            COALESCE(SUM(CASE WHEN profit_loss < 0 THEN profit_loss ELSE 0 END), 0) as total_loss,
            COALESCE(SUM(profit_loss), 0) as net_pnl,
            COALESCE(AVG(CASE WHEN profit_loss > 0 THEN profit_loss END), 0) as avg_profit,
            COALESCE(AVG(CASE WHEN profit_loss < 0 THEN profit_loss END), 0) as avg_loss,
            COALESCE(MAX(profit_loss), 0) as max_profit,
            COALESCE(MIN(profit_loss), 0) as max_loss
        FROM trades
        WHERE trade_type = 'SELL' AND profit_loss IS NOT NULL
        """
    )

    winning_trades = result[0] or 0
    losing_trades = result[1] or 0
    total_profit = float(result[2] or 0)
    total_loss = float(result[3] or 0)
    net_pnl = float(result[4] or 0)
    avg_profit = float(result[5] or 0)
    avg_loss = float(result[6] or 0)
    largest_profit = float(result[7] or 0)
    largest_loss = float(result[8] or 0)

    closed_trades = winning_trades + losing_trades
    win_rate = (winning_trades / closed_trades * 100) if closed_trades > 0 else 0

    return TradeStatistics(
        total_trades=total_trades,
        buy_trades=buy_trades,
        sell_trades=sell_trades,
        winning_trades=winning_trades,
        losing_trades=losing_trades,
        win_rate=win_rate,
        total_profit=total_profit,
        total_loss=total_loss,
        net_pnl=net_pnl,
        avg_profit=avg_profit,
        avg_loss=avg_loss,
        largest_profit=largest_profit,
        largest_loss=largest_loss,
        avg_holding_days=None,  # TODO: Calculate from trade pairs
    )


def record_daily_snapshot() -> bool:
    """Record daily portfolio snapshot."""
    db = get_connection()

    try:
        summary = get_portfolio_summary()
        today = date.today()

        # Get yesterday's snapshot for daily P&L calculation
        yesterday = today - timedelta(days=1)
        prev_snapshot = db.execute_one(
            "SELECT total_value FROM daily_snapshots WHERE snapshot_date = %s",
            (yesterday,)
        )

        daily_pnl = 0.0
        daily_pnl_pct = 0.0
        if prev_snapshot:
            prev_value = float(prev_snapshot[0])
            daily_pnl = summary.total_value - prev_value
            daily_pnl_pct = (daily_pnl / prev_value * 100) if prev_value > 0 else 0

        # Upsert snapshot
        with db.cursor() as cur:
            cur.execute(
                """
                INSERT INTO daily_snapshots
                    (snapshot_date, cash_balance, positions_value, total_value, daily_pnl, daily_pnl_pct)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (snapshot_date)
                DO UPDATE SET
                    cash_balance = EXCLUDED.cash_balance,
                    positions_value = EXCLUDED.positions_value,
                    total_value = EXCLUDED.total_value,
                    daily_pnl = EXCLUDED.daily_pnl,
                    daily_pnl_pct = EXCLUDED.daily_pnl_pct,
                    created_at = CURRENT_TIMESTAMP
                """,
                (
                    today,
                    summary.cash_balance,
                    summary.positions_value,
                    summary.total_value,
                    daily_pnl,
                    daily_pnl_pct,
                )
            )

        logger.info(f"Daily snapshot recorded for {today}")
        return True

    except Exception as e:
        logger.error(f"Failed to record daily snapshot: {e}")
        return False


def get_daily_performance(days: int = 30) -> list[DailyPerformance]:
    """Get daily performance history.

    Args:
        days: Number of days to retrieve

    Returns:
        List of DailyPerformance records
    """
    db = get_connection()

    results = db.execute(
        """
        SELECT snapshot_date, cash_balance, positions_value, total_value, daily_pnl, daily_pnl_pct
        FROM daily_snapshots
        ORDER BY snapshot_date DESC
        LIMIT %s
        """,
        (days,)
    )

    return [
        DailyPerformance(
            date=row[0],
            cash_balance=float(row[1]),
            positions_value=float(row[2]),
            total_value=float(row[3]),
            daily_pnl=float(row[4] or 0),
            daily_pnl_pct=float(row[5] or 0),
        )
        for row in results
    ]
