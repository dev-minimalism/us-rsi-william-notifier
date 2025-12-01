"""Trade recording and position management."""

from datetime import datetime
from decimal import Decimal
from typing import Optional
from dataclasses import dataclass

from ..core.logger import logger
from .connection import get_connection


@dataclass
class Trade:
    """Trade record."""
    id: int
    ticker: str
    trade_type: str
    quantity: Decimal
    price: Decimal
    total_amount: Decimal
    williams_r: Optional[float]
    rsi: Optional[float]
    signal_type: Optional[str]
    profit_loss: Optional[Decimal]
    profit_loss_pct: Optional[float]
    notes: Optional[str]
    executed_at: datetime


@dataclass
class Position:
    """Open position."""
    id: int
    ticker: str
    quantity: Decimal
    avg_price: Decimal
    total_cost: Decimal
    opened_at: datetime
    current_price: Optional[float] = None
    current_value: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    unrealized_pnl_pct: Optional[float] = None


def get_account_cash() -> Decimal:
    """Get current cash balance."""
    db = get_connection()
    result = db.execute_one("SELECT current_cash FROM account LIMIT 1")
    if result:
        return Decimal(str(result[0]))
    return Decimal("0")


def update_account_cash(new_balance: Decimal) -> None:
    """Update account cash balance."""
    db = get_connection()
    db.execute(
        "UPDATE account SET current_cash = %s, updated_at = CURRENT_TIMESTAMP",
        (new_balance,)
    )


def record_trade(
    ticker: str,
    trade_type: str,
    quantity: float,
    price: float,
    williams_r: Optional[float] = None,
    rsi: Optional[float] = None,
    signal_type: Optional[str] = None,
    notes: Optional[str] = None,
) -> Optional[int]:
    """Record a trade and update positions.

    Args:
        ticker: Stock ticker symbol
        trade_type: 'BUY' or 'SELL'
        quantity: Number of shares
        price: Price per share
        williams_r: Williams %R value at time of trade
        rsi: RSI value at time of trade
        signal_type: Type of signal that triggered trade
        notes: Optional notes

    Returns:
        Trade ID if successful
    """
    db = get_connection()
    quantity = Decimal(str(quantity))
    price = Decimal(str(price))
    total_amount = quantity * price

    profit_loss = None
    profit_loss_pct = None

    try:
        with db.cursor() as cur:
            if trade_type == "BUY":
                # Check if we have enough cash
                cash = get_account_cash()
                if cash < total_amount:
                    logger.warning(f"Insufficient cash. Have ${cash:.2f}, need ${total_amount:.2f}")
                    return None

                # Update or create position
                cur.execute(
                    "SELECT id, quantity, avg_price, total_cost FROM positions WHERE ticker = %s",
                    (ticker,)
                )
                existing = cur.fetchone()

                if existing:
                    # Add to existing position
                    old_qty = Decimal(str(existing[1]))
                    old_cost = Decimal(str(existing[3]))
                    new_qty = old_qty + quantity
                    new_cost = old_cost + total_amount
                    new_avg_price = new_cost / new_qty

                    cur.execute(
                        """
                        UPDATE positions
                        SET quantity = %s, avg_price = %s, total_cost = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE ticker = %s
                        """,
                        (new_qty, new_avg_price, new_cost, ticker)
                    )
                else:
                    # Create new position
                    cur.execute(
                        """
                        INSERT INTO positions (ticker, quantity, avg_price, total_cost)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (ticker, quantity, price, total_amount)
                    )

                # Deduct cash
                new_cash = cash - total_amount
                cur.execute(
                    "UPDATE account SET current_cash = %s, updated_at = CURRENT_TIMESTAMP",
                    (new_cash,)
                )

            elif trade_type == "SELL":
                # Get current position
                cur.execute(
                    "SELECT id, quantity, avg_price, total_cost FROM positions WHERE ticker = %s",
                    (ticker,)
                )
                position = cur.fetchone()

                if not position:
                    logger.warning(f"No position found for {ticker}")
                    return None

                pos_qty = Decimal(str(position[1]))
                avg_price = Decimal(str(position[2]))

                if pos_qty < quantity:
                    logger.warning(f"Insufficient shares. Have {pos_qty}, trying to sell {quantity}")
                    return None

                # Calculate profit/loss
                cost_basis = quantity * avg_price
                profit_loss = total_amount - cost_basis
                profit_loss_pct = float((profit_loss / cost_basis) * 100)

                # Update or close position
                new_qty = pos_qty - quantity
                if new_qty == 0:
                    cur.execute("DELETE FROM positions WHERE ticker = %s", (ticker,))
                else:
                    new_cost = new_qty * avg_price
                    cur.execute(
                        """
                        UPDATE positions
                        SET quantity = %s, total_cost = %s, updated_at = CURRENT_TIMESTAMP
                        WHERE ticker = %s
                        """,
                        (new_qty, new_cost, ticker)
                    )

                # Add cash
                cash = get_account_cash()
                new_cash = cash + total_amount
                cur.execute(
                    "UPDATE account SET current_cash = %s, updated_at = CURRENT_TIMESTAMP",
                    (new_cash,)
                )

            # Record trade
            cur.execute(
                """
                INSERT INTO trades (
                    ticker, trade_type, quantity, price, total_amount,
                    williams_r, rsi, signal_type, profit_loss, profit_loss_pct, notes
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    ticker, trade_type, quantity, price, total_amount,
                    williams_r, rsi, signal_type, profit_loss, profit_loss_pct, notes
                )
            )
            trade_id = cur.fetchone()[0]

            logger.info(
                f"Trade recorded: {trade_type} {quantity} {ticker} @ ${price:.2f} "
                f"(Total: ${total_amount:.2f})"
            )

            return trade_id

    except Exception as e:
        logger.error(f"Failed to record trade: {e}")
        raise


def get_trades(
    ticker: Optional[str] = None,
    trade_type: Optional[str] = None,
    limit: int = 100,
) -> list[Trade]:
    """Get trade history.

    Args:
        ticker: Filter by ticker (optional)
        trade_type: Filter by type 'BUY' or 'SELL' (optional)
        limit: Maximum number of trades to return

    Returns:
        List of Trade objects
    """
    db = get_connection()

    query = """
        SELECT id, ticker, trade_type, quantity, price, total_amount,
               williams_r, rsi, signal_type, profit_loss, profit_loss_pct, notes, executed_at
        FROM trades
        WHERE 1=1
    """
    params = []

    if ticker:
        query += " AND ticker = %s"
        params.append(ticker)

    if trade_type:
        query += " AND trade_type = %s"
        params.append(trade_type)

    query += " ORDER BY executed_at DESC LIMIT %s"
    params.append(limit)

    results = db.execute(query, tuple(params))

    return [
        Trade(
            id=row[0],
            ticker=row[1],
            trade_type=row[2],
            quantity=Decimal(str(row[3])),
            price=Decimal(str(row[4])),
            total_amount=Decimal(str(row[5])),
            williams_r=float(row[6]) if row[6] else None,
            rsi=float(row[7]) if row[7] else None,
            signal_type=row[8],
            profit_loss=Decimal(str(row[9])) if row[9] else None,
            profit_loss_pct=float(row[10]) if row[10] else None,
            notes=row[11],
            executed_at=row[12],
        )
        for row in results
    ]


def get_open_positions() -> list[Position]:
    """Get all open positions."""
    db = get_connection()

    results = db.execute(
        """
        SELECT id, ticker, quantity, avg_price, total_cost, opened_at
        FROM positions
        ORDER BY ticker
        """
    )

    return [
        Position(
            id=row[0],
            ticker=row[1],
            quantity=Decimal(str(row[2])),
            avg_price=Decimal(str(row[3])),
            total_cost=Decimal(str(row[4])),
            opened_at=row[5],
        )
        for row in results
    ]


def get_position_by_ticker(ticker: str) -> Optional[Position]:
    """Get position for specific ticker."""
    db = get_connection()

    result = db.execute_one(
        """
        SELECT id, ticker, quantity, avg_price, total_cost, opened_at
        FROM positions
        WHERE ticker = %s
        """,
        (ticker,)
    )

    if result:
        return Position(
            id=result[0],
            ticker=result[1],
            quantity=Decimal(str(result[2])),
            avg_price=Decimal(str(result[3])),
            total_cost=Decimal(str(result[4])),
            opened_at=result[5],
        )
    return None


def close_position(ticker: str, price: float) -> Optional[int]:
    """Close entire position for ticker.

    Args:
        ticker: Stock ticker
        price: Current price per share

    Returns:
        Trade ID if successful
    """
    position = get_position_by_ticker(ticker)
    if not position:
        logger.warning(f"No position found for {ticker}")
        return None

    return record_trade(
        ticker=ticker,
        trade_type="SELL",
        quantity=float(position.quantity),
        price=price,
        signal_type="MANUAL_CLOSE",
    )
