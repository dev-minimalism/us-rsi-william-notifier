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
stock-notifier monitor

# Or run as module
python -m stock_notifier monitor

# Ticker management
stock-notifier list
stock-notifier add TSLA
stock-notifier remove TSLA
stock-notifier search AAPL
stock-notifier count

# Run immediate scan
stock-notifier scan

# Run backtest
stock-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000
```

## Package Structure

```
src/stock_notifier/
├── __init__.py      # Package version
├── __main__.py      # Entry: python -m stock_notifier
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
