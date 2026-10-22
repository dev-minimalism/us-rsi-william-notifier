# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Python package (`src/us_rsi_william_notifier`) that watches US stocks with RSI and Williams %R, sends buy/sell alerts to Telegram, and optionally records paper trades in PostgreSQL. Market data comes from `yahooquery`. One console script, `us-rsi-william-notifier`, exposes everything.

## Commands

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"        # editable install is required (see Gotchas); dev = pytest, pytest-asyncio, ruff
cp .env.example .env

ruff check src                 # lint; currently ~43 findings (mostly import order, 41 auto-fixable)
pytest                         # no tests exist yet; testpaths points to a missing tests/ folder

us-rsi-william-notifier start              # monitor + Telegram bot in one event loop
us-rsi-william-notifier monitor            # monitor only
us-rsi-william-notifier bot                # Telegram bot only
us-rsi-william-notifier list | count | scan
us-rsi-william-notifier add TSLA | remove TSLA | search AA
us-rsi-william-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000
us-rsi-william-notifier paper init | status | trades | stats | execute | reset
us-rsi-william-notifier paper buy AAPL 1000 | paper sell AAPL [--quantity N]
python -m us_rsi_william_notifier <command>    # same CLI
```

## Architecture

`cli/commands.py:main` is the argparse entry point. `start` runs `cli/monitor.run_monitor()` and `cli/bot.run_bot()` together with `asyncio.gather`.

Every signal path goes through one function:

```
data/tickers.load_tickers()  ->  analysis/scanner.scan_stocks()  ->  ScanResult(buy_signals, sell_signals: list[Signal])
                                        |
        +-------------------------------+-------------------------------+---------------------------+
   cli/monitor (Telegram alerts,   cli/bot /scan                  cli/commands scan          cli/commands paper execute
   in-memory last_alert dedupe)                                                              -> database/paper_trading.execute_signals
```

- `scan_stocks` fetches 3 months of daily bars in batches of `BATCH_SIZE` with `BATCH_DELAY` between batches, retries 429s with `5s × 2^attempt` (3 attempts), and evaluates only the last row.
- `core/config.py` holds every tunable: intervals, batch size, indicator thresholds, env vars, and paths. Paths are built from `Path(__file__).parent×4`, i.e. the repo root: `.env`, `data/tickers.json`, `log/`, `output/`.
- `core/logger.py` creates `log/` itself and writes to `log/stock_notifier.log` (midnight rotation, 30 backups) and the console.
- `database/connection.py` is a lazy singleton: the first query opens an `sshtunnel` SSH tunnel and then a `psycopg2` connection through it. There is no direct (non-SSH) connection option. Tables (`account`, `positions`, `trades`, `daily_snapshots`) are created by `paper init`.
- The package `__init__.py` files re-export the public API. When adding a public function, update `__all__` in the subpackage and in the top-level `__init__.py`.

## Signal Logic

- Buy: Williams %R < -80 AND RSI < 30. Sell: Williams %R > -20 AND RSI > 70. Thresholds live in `core/config.py`.
- 14-period on daily bars; only `iloc[-1]` is checked, so during market hours the signal uses today's unfinished bar.
- RSI uses a simple rolling mean, not Wilder smoothing.
- The monitor runs only on weekdays 4:00–20:00 US/Eastern (`core/market.py`). US holidays are not detected.

## Gotchas

- **Editable install only.** Config resolves the repo root from the source file location. A non-editable install looks for `.env` and `data/` next to `site-packages`.
- **Backtest diverges from live.** `analysis/backtest.py` hard-codes RSI < 40 for buys and does not call `generate_signals`. It writes CSV and TXT only; the `[backtest]` extra (openpyxl) is no longer used.
- **Non-atomic trades.** Every `db.execute*()` and `db.cursor()` uses the same connection and commits on exit. `record_trade` calls `get_account_cash()` inside its own cursor block, so in the SELL path the position change is committed before the cash update and trade insert run.
- **Position size** is 10% of current cash, not of total portfolio value (the docstring says portfolio).
- **The monitor never trades.** Paper trades happen only through `paper execute` / `paper buy` / `paper sell`. Nothing writes `daily_snapshots` (`record_daily_snapshot()` has no caller).
- **Bot access control.** `run_bot()` registers every command from its `commands` dict with `filters.Chat(TELEGRAM_CHAT_ID)` and refuses to start without a numeric chat ID. Add new commands to that dict, not with a separate `add_handler`, or they will answer any chat (`/init confirm` truncates all paper-trading tables).
- `last_alert` is updated even when the Telegram send fails, because `send_message` returns `False` instead of raising.
- ruff config in `pyproject.toml` uses deprecated top-level `select`/`ignore`/`isort` keys (ruff prints a warning; move them under `[tool.ruff.lint]`).

## Conventions

- 4-space indentation, type hints, English docstrings.
- Log and Telegram messages are in English with emoji.
