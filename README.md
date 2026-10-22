# US Stock RSI-Williams %R Notifier

[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A Python package that watches US stocks with the RSI and Williams %R indicators and sends buy/sell signals to Telegram.

## Features

- **Monitoring**: Analyzes every ticker in the list every 30 minutes during US trading hours (premarket to after-hours).
- **Telegram alerts**: Sends a message when a buy or sell signal appears.
- **Ticker management**: Add or remove tickers from the CLI or from Telegram, without restarting.
- **Backtesting**: Tests the strategy on historical daily data.
- **Paper trading**: Records virtual trades in PostgreSQL, either manually or from current signals.
- **Library use**: Indicator, scanner, and market-hours functions can be imported.

## Requirements

- Python 3.11 or later
- A Telegram bot token and the chat ID that should receive alerts
- For paper trading only: a PostgreSQL server reachable through SSH

## Installation

```bash
git clone https://github.com/dev-minimalism/us-rsi-william-notifier.git
cd us-rsi-william-notifier

python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

pip install -e .
```

Use the editable install (`-e`).
The package finds `.env`, `data/`, `log/`, and `output/` relative to the repository folder.
A regular install cannot find them.

## Configuration

```bash
cp .env.example .env
```

| Variable | Needed for | Default |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Alerts and the Telegram bot | – |
| `TELEGRAM_CHAT_ID` | Alerts and the Telegram bot (numeric ID) | – |
| `SSH_HOST`, `SSH_USER`, `SSH_KEY_PATH` | Paper trading | `SSH_KEY_PATH=~/.ssh/id_rsa` |
| `SSH_PORT` | Paper trading | `22` |
| `DB_HOST`, `DB_PORT`, `DB_NAME` | Paper trading | `localhost`, `5432`, `us_rsi_william_notifier_db` |
| `DB_USER`, `DB_PASSWORD` | Paper trading | – |
| `PAPER_TRADING_INITIAL_CASH` | Paper trading | `100000` |

`DB_HOST` and `DB_PORT` are seen from the SSH server, because the database connection always goes through an SSH tunnel.

### Telegram bot setup

1. Search for `@BotFather` on Telegram.
2. Create a new bot with the `/newbot` command.
3. Put the token in `TELEGRAM_BOT_TOKEN` in `.env`.

## Usage

All commands are also available as `python -m us_rsi_william_notifier <command>`.

### Run the monitor and the bot

```bash
us-rsi-william-notifier start      # monitor + Telegram bot in one process (recommended)
us-rsi-william-notifier monitor    # monitor only
us-rsi-william-notifier bot        # Telegram bot only
```

Run in the background:

```bash
nohup us-rsi-william-notifier start > /dev/null 2>&1 &

ps aux | grep us-rsi-william-notifier   # check the process
tail -f log/stock_notifier.log          # follow the log
pkill -f "us-rsi-william-notifier"      # stop
```

Or use `screen` / `tmux`:

```bash
screen -S notifier                # tmux new -s notifier
us-rsi-william-notifier start
# Ctrl+A, D to detach             # Ctrl+B, D
screen -r notifier                # tmux attach -t notifier
```

Logs go to `log/stock_notifier.log` and to the console.
The log file rotates at midnight (for example `stock_notifier.log.20251201`) and is kept for 30 days.

### Manage tickers

The ticker list is stored in `data/tickers.json`.
If the file is missing, it is recreated with 50 default tickers.

```bash
us-rsi-william-notifier list           # show all tickers
us-rsi-william-notifier count          # show the number of tickers
us-rsi-william-notifier add TSLA       # add (checks that the ticker has price data)
us-rsi-william-notifier remove TSLA    # remove
us-rsi-william-notifier search AA      # find tickers containing "AA"
us-rsi-william-notifier scan           # analyze all tickers now and print signals
```

The monitor rereads the list every cycle, so changes apply within 30 minutes.

### Backtest

```bash
us-rsi-william-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000
```

- The backtest runs on every ticker in `data/tickers.json`.
- `--cash` is the starting cash per ticker.
- The values above are the defaults.
- Results are saved to `output/backtest_<timestamp>.csv` and `output/backtest_summary_<timestamp>.txt`.
- The backtest buys when RSI < 40, not RSI < 30 like the live signal.

### Paper trading

```bash
us-rsi-william-notifier paper init [--cash 100000]   # create tables and the account
us-rsi-william-notifier paper status                 # cash, positions, P&L
us-rsi-william-notifier paper trades [--limit 20]    # trade history
us-rsi-william-notifier paper stats                  # win rate and P&L statistics
us-rsi-william-notifier paper buy AAPL 1000          # buy $1,000 of AAPL at the current price
us-rsi-william-notifier paper sell AAPL [--quantity 2]   # sell all (or some) AAPL shares
us-rsi-william-notifier paper execute                # scan now and trade on the signals
us-rsi-william-notifier paper reset [--cash 100000]  # delete all paper trading data
```

How `paper execute` trades:

1. It scans all tickers.
2. It sells first. For each sell signal, it sells the whole position. Tickers with no position are skipped.
3. It buys next. For each buy signal, it spends 10% of the current cash. Tickers already held are skipped.

The monitor does not trade by itself.
To trade on signals regularly, run `paper execute` on a schedule (for example with cron).

### Telegram bot commands

| Command | Action |
|---|---|
| `/add TICKER` | Add a ticker |
| `/remove TICKER` | Remove a ticker |
| `/list` | Show all tickers |
| `/count` | Show the number of tickers |
| `/search KEYWORD` | Find tickers containing the keyword |
| `/reset` | Replace the list with the 50 default tickers |
| `/scan` | Analyze all tickers now and show signals |
| `/status` | Paper trading portfolio status |
| `/trades [N]` | Last N trades (default 10, max 20) |
| `/stats` | Paper trading statistics |
| `/init` | Delete all paper trading data. Send `/init confirm [cash]` to proceed. |
| `/help` | Show help |

The bot answers only the chat set in `TELEGRAM_CHAT_ID`.
Commands from any other chat are ignored.
The bot does not start if `TELEGRAM_CHAT_ID` is missing or not a number.

### Use as a library

```python
from us_rsi_william_notifier import (
    calculate_rsi,
    calculate_williams_r,
    generate_signals,
    scan_stocks,
    load_tickers,
    get_market_status,
)

is_trading, info, status = get_market_status()
print(f"Market: {status.value}")

# data: a DataFrame with 'high', 'low', 'close' columns
rsi = calculate_rsi(data)
williams_r = calculate_williams_r(data)
buy_signals, sell_signals = generate_signals(williams_r, rsi)

# inside an async function
result = await scan_stocks(load_tickers())
```

## How it works

### Signals

| Signal | Condition |
|---|---|
| 🟢 Buy | Williams %R < -80 **and** RSI < 30 |
| 🔴 Sell | Williams %R > -20 **and** RSI > 70 |

- Both indicators use a 14-day period on 3 months of daily data.
- Only the most recent daily bar is checked. During market hours, that bar is today's unfinished bar.
- RSI uses a simple moving average, not Wilder's smoothing. Values can differ from charting tools.
- The monitor sends a signal once. It sends the same signal for the same ticker again only after the opposite signal. This memory is cleared on restart.

### Schedule

- The monitor analyzes on weekdays from 4:00 to 20:00 US Eastern time:
  - Premarket: 4:00–9:30
  - Regular: 9:30–16:00
  - After-hours: 16:00–20:00
- US market holidays are not detected.
- Data is fetched from Yahoo Finance (`yahooquery`) in batches of 10 tickers, with a 3-second pause between batches.
- On a rate-limit error (429), a batch is tried up to 3 times, waiting 5 and then 10 seconds.
- A heartbeat message is sent when the monitor starts and every 6 hours after that.

## Backtest results

These results come from an earlier version of the backtest script.
It used a different ticker list (14 tickers), so the numbers will not match a run of the current code.

Period: 2022-01-05 ~ 2025-01-05, 1,000 USD per ticker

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

## Project structure

```
us-rsi-william-notifier/
├── src/us_rsi_william_notifier/
│   ├── core/            # Config, logger, market hours
│   ├── analysis/        # Indicators, scanner, backtest
│   ├── notification/    # Telegram messages
│   ├── data/            # Ticker list
│   ├── database/        # Paper trading (PostgreSQL over SSH)
│   └── cli/             # CLI commands, monitor, Telegram bot
├── data/tickers.json    # Ticker list
├── pyproject.toml
└── .env.example
```

## License

[MIT](LICENSE)
