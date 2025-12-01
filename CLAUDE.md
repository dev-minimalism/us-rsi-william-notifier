# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

US Stock RSI-Williams %R Notifier - A Python async bot that monitors 70+ US stocks using technical indicators (RSI and Williams %R) and sends buy/sell signals via Telegram. Features real-time monitoring, dynamic ticker management, backtesting, and market-hours awareness.

## Commands

### Run the Bot
```bash
# Setup
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run main monitoring bot
python3 us-rsi-william-notifier-with-scan.py

# Run indefinitely (background)
nohup python3 us-rsi-william-notifier-with-scan.py > /dev/null 2>&1 &
```

### Backtesting
```bash
python3 us-rsi-william-backtest.py
# Outputs CSV and text reports to output_files/
```

### Ticker Management (CLI)
```bash
python3 ticker_manager_cli.py add TSLA
python3 ticker_manager_cli.py remove TSLA
python3 ticker_manager_cli.py list
python3 ticker_manager_cli.py search AAPL
python3 ticker_manager_cli.py count
```

## Architecture

### Entry Points
- `us-rsi-william-notifier-with-scan.py` - Main async monitoring loop with market hours detection, batch processing (10 tickers/batch, 3s delay), 30-min analysis cycles, 6-hour heartbeats
- `us-rsi-william-backtest.py` - Backtesting engine for historical performance analysis
- `ticker_manager_cli.py` - CLI for ticker list management

### Core Modules
- `ticker_manager.py` - Ticker file I/O, market status detection, data fetching with retry/backoff
- `stock_scanner.py` - Unified async scanning for main bot and CLI
- `tech_indicator/indicator.py` - RSI and Williams %R calculations, signal generation
- `message/telegram_message.py` - Async Telegram integration
- `config/config.py` - Environment variable loading (tokens)
- `logger/logger.py` - Rotating file handler setup

### Data Files
- `tickers.json` - Persistent ticker list (auto-reloaded each cycle)
- `log/rsi_william_usa.log` - Rotating logs (10MB, 5 backups)
- `output_files/` - Backtest results

## Technical Indicator Logic

**Buy Signal:** Williams %R < -80 AND RSI < 30 (oversold)
**Sell Signal:** Williams %R > -20 AND RSI > 70 (overbought)

Both indicators use 14-period calculations on 3-month historical data.

## Environment Setup

Copy `.env.example` to `.env` and fill in your values:
```bash
cp .env.example .env
```

`.env` file:
```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

## Key Patterns

- **Rate Limiting:** Yahoo Finance API has limits - code uses batch processing and exponential backoff (5s × 2^attempt) for 429 errors
- **Market Hours:** Different behavior for premarket (4-9:30 AM ET), regular (9:30 AM-4 PM ET), after-hours (4-8 PM ET), weekends
- **Async/Await:** All I/O operations use async patterns
- **Korean Comments:** Codebase uses Korean language for comments and log messages
