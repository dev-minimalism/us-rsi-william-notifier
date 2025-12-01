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
```

## Package Structure

```
src/us_rsi_william_notifier/
├── __init__.py      # Package exports
├── __main__.py      # Entry: python -m us_rsi_william_notifier
├── cli.py           # CLI commands (argparse)
├── config.py        # Configuration from .env
├── logger.py        # Rotating file logger
├── indicators.py    # RSI, Williams %R calculations
├── scanner.py       # Stock scanning with batching
├── telegram.py      # Telegram messaging
├── tickers.py       # Ticker list management
├── market.py        # Market hours detection
├── monitor.py       # Main monitoring loop
├── backtest.py      # Backtesting engine
└── bot.py           # Telegram bot commands
```

## Using as a Library

```python
from us_rsi_william_notifier import (
    calculate_rsi,
    calculate_williams_r,
    generate_signals,
    scan_stocks,
    load_tickers,
    get_market_status,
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
# Edit .env with your Telegram credentials
```

## Key Patterns

- **Rate Limiting:** Batch processing (10 tickers/batch) with exponential backoff for Yahoo Finance API
- **Market Hours:** Handles premarket, regular, after-hours, weekends (US Eastern time)
- **Async:** All I/O operations use async/await
- **Data:** Tickers stored in `data/tickers.json`, logs in `log/`, backtest output in `output/`
