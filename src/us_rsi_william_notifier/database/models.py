"""Database models and schema initialization."""

from ..core.logger import logger
from .connection import get_connection


# SQL statements for table creation
CREATE_TABLES_SQL = """
-- Account table: tracks paper trading account balance
CREATE TABLE IF NOT EXISTS account (
    id SERIAL PRIMARY KEY,
    initial_cash DECIMAL(15, 2) NOT NULL,
    current_cash DECIMAL(15, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Positions table: current open positions
CREATE TABLE IF NOT EXISTS positions (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL UNIQUE,
    quantity DECIMAL(15, 6) NOT NULL,
    avg_price DECIMAL(15, 4) NOT NULL,
    total_cost DECIMAL(15, 2) NOT NULL,
    opened_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Trades table: all trade history
CREATE TABLE IF NOT EXISTS trades (
    id SERIAL PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    trade_type VARCHAR(10) NOT NULL,  -- 'BUY' or 'SELL'
    quantity DECIMAL(15, 6) NOT NULL,
    price DECIMAL(15, 4) NOT NULL,
    total_amount DECIMAL(15, 2) NOT NULL,
    williams_r DECIMAL(10, 4),
    rsi DECIMAL(10, 4),
    signal_type VARCHAR(20),  -- 'BUY_SIGNAL', 'SELL_SIGNAL', 'MANUAL'
    profit_loss DECIMAL(15, 2),  -- Only for SELL trades
    profit_loss_pct DECIMAL(10, 4),  -- Percentage
    notes TEXT,
    executed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Daily snapshots for performance tracking
CREATE TABLE IF NOT EXISTS daily_snapshots (
    id SERIAL PRIMARY KEY,
    snapshot_date DATE NOT NULL UNIQUE,
    cash_balance DECIMAL(15, 2) NOT NULL,
    positions_value DECIMAL(15, 2) NOT NULL,
    total_value DECIMAL(15, 2) NOT NULL,
    daily_pnl DECIMAL(15, 2),
    daily_pnl_pct DECIMAL(10, 4),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_trades_ticker ON trades(ticker);
CREATE INDEX IF NOT EXISTS idx_trades_executed_at ON trades(executed_at);
CREATE INDEX IF NOT EXISTS idx_trades_trade_type ON trades(trade_type);
CREATE INDEX IF NOT EXISTS idx_positions_ticker ON positions(ticker);
CREATE INDEX IF NOT EXISTS idx_daily_snapshots_date ON daily_snapshots(snapshot_date);
"""


def init_database(initial_cash: float = 100000.0) -> bool:
    """Initialize database tables and account.

    Args:
        initial_cash: Initial paper trading cash balance

    Returns:
        True if successful
    """
    db = get_connection()

    try:
        with db.cursor() as cur:
            # Create tables
            cur.execute(CREATE_TABLES_SQL)
            logger.info("Database tables created/verified")

            # Check if account exists
            cur.execute("SELECT COUNT(*) FROM account")
            count = cur.fetchone()[0]

            if count == 0:
                # Initialize account with starting cash
                cur.execute(
                    """
                    INSERT INTO account (initial_cash, current_cash)
                    VALUES (%s, %s)
                    """,
                    (initial_cash, initial_cash)
                )
                logger.info(f"Account initialized with ${initial_cash:,.2f}")
            else:
                logger.info("Account already exists")

        return True

    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


def reset_database(initial_cash: float = 100000.0) -> bool:
    """Reset all paper trading data.

    Args:
        initial_cash: Initial cash balance for new account

    Returns:
        True if successful
    """
    db = get_connection()

    try:
        with db.cursor() as cur:
            # Clear all data
            cur.execute("TRUNCATE TABLE trades, positions, daily_snapshots, account RESTART IDENTITY CASCADE")

            # Reinitialize account
            cur.execute(
                """
                INSERT INTO account (initial_cash, current_cash)
                VALUES (%s, %s)
                """,
                (initial_cash, initial_cash)
            )

        logger.info(f"Database reset. Account initialized with ${initial_cash:,.2f}")
        return True

    except Exception as e:
        logger.error(f"Failed to reset database: {e}")
        raise
