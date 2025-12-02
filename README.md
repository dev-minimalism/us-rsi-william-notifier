# US Stock RSI-Williams %R Notifier

[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A Python package that monitors US stocks using RSI and Williams %R technical indicators, sending buy/sell signals via Telegram.

## Features

- **Real-time Monitoring**: Analyzes 70+ stocks every 30 minutes
- **Dynamic Ticker Management**: Add/remove tickers at runtime
- **Telegram Notifications**: Instant alerts for buy/sell signals
- **Backtesting**: Validate strategy performance with historical data
- **Paper Trading**: Virtual trading with PostgreSQL storage
- **Market Hours Detection**: Handles premarket, regular hours, after-hours, and weekends
- **Library Support**: Import and use in your own projects

## Installation

```bash
# Clone repository
git clone https://github.com/dev-minimalism/us-rsi-william-notifier.git
cd us-rsi-william-notifier

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install package
pip install -e .

# Or with backtest support (Excel export)
pip install -e ".[backtest]"
```

## Configuration

```bash
cp .env.example .env
```

Edit `.env`:
```bash
# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Paper Trading (PostgreSQL via SSH tunnel)
SSH_HOST=your_server_ip
SSH_USER=your_ssh_user
SSH_KEY_PATH=~/.ssh/id_rsa
DB_HOST=localhost
DB_PORT=5432
DB_NAME=us_rsi_william_notifier_db
DB_USER=your_db_user
DB_PASSWORD=your_db_password
PAPER_TRADING_INITIAL_CASH=100000
```

### Telegram Bot Setup

1. Search for @BotFather on Telegram
2. Create a new bot with `/newbot` command
3. Copy the token to your `.env` file

## Usage

### CLI Commands

```bash
# Start monitor + bot together (recommended)
us-rsi-william-notifier start

# Or run separately
us-rsi-william-notifier monitor    # Auto monitoring only
us-rsi-william-notifier bot        # Telegram bot only

# Or run as module
python -m us_rsi_william_notifier start

# Ticker management
us-rsi-william-notifier list              # Show all tickers
us-rsi-william-notifier add TSLA          # Add ticker
us-rsi-william-notifier remove TSLA       # Remove ticker
us-rsi-william-notifier search AAPL       # Search tickers
us-rsi-william-notifier count             # Show count

# Immediate scan
us-rsi-william-notifier scan

# Backtest
us-rsi-william-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000

# Paper Trading
us-rsi-william-notifier paper init              # Initialize database
us-rsi-william-notifier paper status            # Portfolio status
us-rsi-william-notifier paper trades            # Trade history
us-rsi-william-notifier paper stats             # Statistics
us-rsi-william-notifier paper buy AAPL 1000     # Buy $1000 of AAPL
us-rsi-william-notifier paper sell AAPL         # Sell all shares
us-rsi-william-notifier paper execute           # Auto-execute signals
us-rsi-william-notifier paper reset             # Reset all data
```

### Using as a Library

```python
from us_rsi_william_notifier import (
    calculate_rsi,
    calculate_williams_r,
    generate_signals,
    scan_stocks,
    load_tickers,
    get_market_status,
    MarketStatus,
)

# Check market status
is_open, info, status = get_market_status()
print(f"Market is {'open' if is_open else 'closed'}: {status}")

# Calculate indicators
import pandas as pd
data = pd.DataFrame({'high': [...], 'low': [...], 'close': [...]})
rsi = calculate_rsi(data)
williams_r = calculate_williams_r(data)
buy_signals, sell_signals = generate_signals(williams_r, rsi)
```

### Telegram Bot Commands

**Ticker Management**
- `/add TICKER` - Add ticker (e.g., `/add TSLA`)
- `/remove TICKER` - Remove ticker
- `/list` - Show monitored tickers
- `/scan` - Run immediate scan
- `/reset` - Reset to default tickers

**Paper Trading**
- `/status` - Portfolio status
- `/trades [N]` - Recent trades (default: 10)
- `/stats` - Trading statistics (win rate, P&L)
- `/init` - Initialize paper trading (requires confirmation)

- `/help` - Show help

### Background Execution

Run in background on a server using `nohup`:

```bash
# Start in background
nohup us-rsi-william-notifier start > /dev/null 2>&1 &

# Check process
ps aux | grep us-rsi-william-notifier

# View logs (auto-saved to log/ folder by date)
tail -f log/stock_notifier.log

# Stop process
pkill -f "us-rsi-william-notifier"
```

> Logs are saved to `log/stock_notifier.log` and rotated daily at midnight (e.g., `stock_notifier.log.20251201`). Retained for 30 days.

**Recommended: Use screen or tmux**

```bash
# Using screen
screen -S notifier
us-rsi-william-notifier start
# Ctrl+A, D to detach

# Reattach
screen -r notifier

# Using tmux
tmux new -s notifier
us-rsi-william-notifier start
# Ctrl+B, D to detach

# Reattach
tmux attach -t notifier
```

## Trading Strategy

**Buy Signal**
- Williams %R < -80 (oversold)
- RSI < 30 (oversold)

**Sell Signal**
- Williams %R > -20 (overbought)
- RSI > 70 (overbought)

## Backtest Results

Period: 2022-01-05 ~ 2025-01-05

```
Total Initial Cash: 14,000 USD
Total Final Value: 24,514 USD
Total Profit: 10,514 USD
Total Return Rate: 75.10%
Annualized Return: 32.10%

Top Performers:
- AVGO: +248.96%
- NVDA: +202.80%
- AMZN: +92.37%
```

## Project Structure

```
us-rsi-william-notifier/
├── src/us_rsi_william_notifier/
│   ├── __init__.py          # Public API
│   ├── core/                 # Config, logger, market
│   ├── analysis/             # Indicators, scanner, backtest
│   ├── notification/         # Telegram
│   ├── data/                 # Ticker management
│   ├── database/             # Paper trading (PostgreSQL)
│   └── cli/                  # CLI, monitor, bot
├── data/                     # Ticker data files
├── pyproject.toml            # Package config
└── .env.example              # Environment template
```

## License

MIT