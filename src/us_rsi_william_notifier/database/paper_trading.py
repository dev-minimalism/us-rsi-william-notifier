"""Paper trading execution service."""

from decimal import Decimal
from typing import Optional

from yahooquery import Ticker

from ..core.config import PAPER_TRADING_INITIAL_CASH
from ..core.logger import logger
from ..analysis.scanner import Signal
from .connection import get_connection
from .trades import record_trade, get_position_by_ticker, get_account_cash, get_open_positions
from .statistics import get_current_prices


def get_current_price(ticker: str) -> Optional[float]:
    """Get current price for a single ticker."""
    prices = get_current_prices([ticker])
    return prices.get(ticker)


def calculate_position_size(
    cash: float,
    price: float,
    max_position_pct: float = 10.0,
) -> float:
    """Calculate position size based on available cash.

    Args:
        cash: Available cash
        price: Current price per share
        max_position_pct: Maximum percentage of portfolio for single position

    Returns:
        Number of shares to buy
    """
    max_amount = cash * (max_position_pct / 100)
    shares = max_amount / price
    return round(shares, 4)


def execute_buy_signal(
    signal: Signal,
    max_position_pct: float = 10.0,
) -> Optional[int]:
    """Execute paper trade for buy signal.

    Args:
        signal: Buy signal from scanner
        max_position_pct: Maximum percentage of portfolio for single position

    Returns:
        Trade ID if executed, None if skipped
    """
    # Check if we already have a position
    existing = get_position_by_ticker(signal.ticker)
    if existing:
        logger.info(f"Skipping buy for {signal.ticker}: already have position")
        return None

    # Get current price
    price = get_current_price(signal.ticker)
    if not price:
        logger.warning(f"Could not get current price for {signal.ticker}")
        price = signal.price  # Use signal price as fallback

    # Calculate position size
    cash = float(get_account_cash())
    if cash <= 0:
        logger.warning("No cash available for trading")
        return None

    quantity = calculate_position_size(cash, price, max_position_pct)
    if quantity <= 0:
        logger.warning(f"Position size too small for {signal.ticker}")
        return None

    # Execute trade
    trade_id = record_trade(
        ticker=signal.ticker,
        trade_type="BUY",
        quantity=quantity,
        price=price,
        williams_r=signal.williams_r,
        rsi=signal.rsi,
        signal_type="BUY_SIGNAL",
        notes=f"Auto-executed from buy signal on {signal.date}",
    )

    if trade_id:
        logger.info(f"Executed BUY: {quantity} {signal.ticker} @ ${price:.2f}")

    return trade_id


def execute_sell_signal(signal: Signal) -> Optional[int]:
    """Execute paper trade for sell signal.

    Args:
        signal: Sell signal from scanner

    Returns:
        Trade ID if executed, None if skipped
    """
    # Check if we have a position
    position = get_position_by_ticker(signal.ticker)
    if not position:
        logger.info(f"Skipping sell for {signal.ticker}: no position")
        return None

    # Get current price
    price = get_current_price(signal.ticker)
    if not price:
        logger.warning(f"Could not get current price for {signal.ticker}")
        price = signal.price

    # Sell entire position
    trade_id = record_trade(
        ticker=signal.ticker,
        trade_type="SELL",
        quantity=float(position.quantity),
        price=price,
        williams_r=signal.williams_r,
        rsi=signal.rsi,
        signal_type="SELL_SIGNAL",
        notes=f"Auto-executed from sell signal on {signal.date}",
    )

    if trade_id:
        logger.info(f"Executed SELL: {position.quantity} {signal.ticker} @ ${price:.2f}")

    return trade_id


def execute_signals(
    buy_signals: list[Signal],
    sell_signals: list[Signal],
    max_position_pct: float = 10.0,
) -> dict:
    """Execute paper trades for all signals.

    Args:
        buy_signals: List of buy signals
        sell_signals: List of sell signals
        max_position_pct: Maximum position size as percentage of portfolio

    Returns:
        Dictionary with execution results
    """
    results = {
        "buy_executed": 0,
        "buy_skipped": 0,
        "sell_executed": 0,
        "sell_skipped": 0,
        "errors": [],
    }

    # Execute sell signals first (to free up cash)
    for signal in sell_signals:
        try:
            trade_id = execute_sell_signal(signal)
            if trade_id:
                results["sell_executed"] += 1
            else:
                results["sell_skipped"] += 1
        except Exception as e:
            results["errors"].append(f"SELL {signal.ticker}: {str(e)}")
            logger.error(f"Error executing sell for {signal.ticker}: {e}")

    # Execute buy signals
    for signal in buy_signals:
        try:
            trade_id = execute_buy_signal(signal, max_position_pct)
            if trade_id:
                results["buy_executed"] += 1
            else:
                results["buy_skipped"] += 1
        except Exception as e:
            results["errors"].append(f"BUY {signal.ticker}: {str(e)}")
            logger.error(f"Error executing buy for {signal.ticker}: {e}")

    return results


def update_positions_value() -> dict:
    """Update unrealized P&L for all open positions.

    Returns:
        Dictionary with position values
    """
    positions = get_open_positions()
    if not positions:
        return {}

    tickers = [p.ticker for p in positions]
    prices = get_current_prices(tickers)

    position_values = {}
    for pos in positions:
        current_price = prices.get(pos.ticker)
        if current_price:
            current_value = float(pos.quantity) * current_price
            cost_basis = float(pos.total_cost)
            unrealized_pnl = current_value - cost_basis
            unrealized_pnl_pct = (unrealized_pnl / cost_basis) * 100

            position_values[pos.ticker] = {
                "quantity": float(pos.quantity),
                "avg_price": float(pos.avg_price),
                "current_price": current_price,
                "cost_basis": cost_basis,
                "current_value": current_value,
                "unrealized_pnl": unrealized_pnl,
                "unrealized_pnl_pct": unrealized_pnl_pct,
            }

    return position_values
