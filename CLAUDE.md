# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

US Stock RSI-Williams %R Notifier - A Python package that monitors US stocks using technical indicators (RSI and Williams %R) and sends buy/sell signals via Telegram.

## Commands

```bash
# Install in development mode
pip install -e .

# Or install with backtest support
pip install -e ".[backtest]"

# Run the monitor
us-rsi-william-notifier monitor

# Run the Telegram bot
us-rsi-william-notifier bot

# Or run as module
python -m us_rsi_william_notifier monitor

# Ticker management
us-rsi-william-notifier list
us-rsi-william-notifier add TSLA
us-rsi-william-notifier remove TSLA
us-rsi-william-notifier search AAPL
us-rsi-william-notifier count

# Run immediate scan
us-rsi-william-notifier scan

# Run backtest
us-rsi-william-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000

# Paper trading
us-rsi-william-notifier paper init              # Initialize database
us-rsi-william-notifier paper status            # Portfolio status
us-rsi-william-notifier paper trades            # Trade history
us-rsi-william-notifier paper stats             # Trade statistics
us-rsi-william-notifier paper buy AAPL 1000     # Buy $1000 of AAPL
us-rsi-william-notifier paper sell AAPL         # Sell all AAPL
us-rsi-william-notifier paper execute           # Auto-execute signals
us-rsi-william-notifier paper reset             # Reset all data
```

## Package Structure

```
src/us_rsi_william_notifier/
├── __init__.py              # Public API exports
├── __main__.py              # Entry: python -m us_rsi_william_notifier
├── core/                    # Core functionality
│   ├── __init__.py
│   ├── config.py            # Configuration from .env
│   ├── logger.py            # Rotating file logger
│   └── market.py            # Market hours detection
├── analysis/                # Technical analysis
│   ├── __init__.py
│   ├── indicators.py        # RSI, Williams %R calculations
│   ├── scanner.py           # Stock scanning with batching
│   └── backtest.py          # Backtesting engine
├── notification/            # External notifications
│   ├── __init__.py
│   └── telegram.py          # Telegram messaging
├── data/                    # Data management
│   ├── __init__.py
│   └── tickers.py           # Ticker list management
├── database/                # Paper trading database (PostgreSQL)
│   ├── __init__.py
│   ├── connection.py        # SSH tunnel + PostgreSQL connection
│   ├── models.py            # Database schema and initialization
│   ├── trades.py            # Trade recording and positions
│   ├── statistics.py        # Portfolio stats and metrics
│   └── paper_trading.py     # Signal execution service
└── cli/                     # Command-line interface
    ├── __init__.py
    ├── commands.py          # CLI commands (argparse)
    ├── monitor.py           # Main monitoring loop
    └── bot.py               # Telegram bot commands
```

## Using as a Library

```python
from us_rsi_william_notifier import (
    # Analysis
    calculate_rsi,
    calculate_williams_r,
    generate_signals,
    scan_stocks,
    Signal,
    ScanResult,
    # Data
    load_tickers,
    add_ticker,
    # Core
    get_market_status,
    MarketStatus,
)

# Check market status
is_open, info, status = get_market_status()

# Load and scan tickers
tickers = load_tickers()
result = await scan_stocks(tickers)
```

## Technical Indicators

**Buy Signal:** Williams %R < -80 AND RSI < 30
**Sell Signal:** Williams %R > -20 AND RSI > 70

## Environment Setup

```bash
cp .env.example .env
# Edit .env with your credentials
```

Required for monitoring:
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`

Required for paper trading:
- `SSH_HOST`, `SSH_USER`, `SSH_KEY_PATH` - SSH tunnel config
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` - PostgreSQL config
- `PAPER_TRADING_INITIAL_CASH` - Starting capital (default: $100,000)

## Key Patterns

- **Rate Limiting:** Batch processing (10 tickers/batch) with exponential backoff for Yahoo Finance API
- **Market Hours:** Handles premarket, regular, after-hours, weekends (US Eastern time)
- **Async:** All I/O operations use async/await
- **Data:** Tickers stored in `data/tickers.json`, logs in `log/`, backtest output in `output/`
- **Paper Trading:** PostgreSQL via SSH tunnel, max 10% position size, sells executed before buys
