"""Command-line interface."""

import argparse
import asyncio
import sys

from ..data import load_tickers, add_ticker, remove_ticker, search_tickers
from ..analysis import scan_stocks, format_signal_message, run_backtest, save_backtest_results


def cmd_list() -> None:
    """List all monitored tickers."""
    tickers = load_tickers()

    if not tickers:
        print("📭 No tickers in monitoring list")
        return

    print(f"\n📊 Monitoring {len(tickers)} tickers:\n")
    print("=" * 60)

    sorted_tickers = sorted(tickers)
    for i in range(0, len(sorted_tickers), 5):
        line = sorted_tickers[i:i + 5]
        print(", ".join(f"{t:8}" for t in line))

    print("=" * 60)


def cmd_add(ticker: str) -> None:
    """Add a ticker."""
    print(f"🔍 Validating {ticker}...")
    success, message = add_ticker(ticker)
    print(f"{'✅' if success else '❌'} {message}")


def cmd_remove(ticker: str) -> None:
    """Remove a ticker."""
    success, message = remove_ticker(ticker)
    print(f"{'✅' if success else '❌'} {message}")


def cmd_search(keyword: str) -> None:
    """Search for tickers."""
    matches = search_tickers(keyword)
    if matches:
        print(f"\n🔍 Found {len(matches)} ticker(s) matching '{keyword}':")
        print(", ".join(matches))
    else:
        print(f"❌ No tickers found matching '{keyword}'")


def cmd_count() -> None:
    """Show ticker count."""
    tickers = load_tickers()
    print(f"📊 Currently monitoring {len(tickers)} ticker(s)")


def cmd_scan() -> None:
    """Run immediate scan."""
    tickers = load_tickers()

    if not tickers:
        print("❌ No tickers to scan")
        return

    print(f"🔍 Scanning {len(tickers)} tickers...")

    result = asyncio.run(scan_stocks(tickers))

    print(f"\n✅ Scan completed!")
    print(f"📊 Analyzed: {result.analyzed_count}/{len(tickers)}")
    print(f"🎯 Signals: {result.signal_count}")
    print(f"  🟢 Buy: {len(result.buy_signals)}")
    print(f"  🔴 Sell: {len(result.sell_signals)}")

    if result.buy_signals:
        print("\n━━━━━ 🟢 BUY SIGNALS ━━━━━")
        for signal in result.buy_signals:
            print(format_signal_message(signal))
            print()

    if result.sell_signals:
        print("━━━━━ 🔴 SELL SIGNALS ━━━━━")
        for signal in result.sell_signals:
            print(format_signal_message(signal))
            print()

    if not result.buy_signals and not result.sell_signals:
        print("\nℹ️ No trading signals detected.")


def cmd_backtest(start: str, end: str, cash: float) -> None:
    """Run backtest."""
    tickers = load_tickers()

    if not tickers:
        print("❌ No tickers for backtest")
        return

    print(f"📊 Running backtest on {len(tickers)} tickers...")
    print(f"📅 Period: {start} to {end}")
    print(f"💰 Initial cash per ticker: ${cash:,.0f}\n")

    results_df, summary = run_backtest(tickers, start, end, cash)

    print("\n=== Overall Performance ===")
    print(f"Total Initial: ${summary['total_initial_cash']:,.0f}")
    print(f"Total Final: ${summary['total_final_value']:,.2f}")
    print(f"Total Profit: ${summary['total_profit']:,.2f}")
    print(f"Total Return: {summary['total_return_rate']:.2f}%")
    print(f"Annualized Return: {summary['annualized_return']:.2f}%")

    print("\n=== Yearly Returns ===")
    for year, ret in sorted(summary["year_avg_returns"].items()):
        print(f"{year}: {ret:.2f}%")

    save_backtest_results(results_df, summary, tickers, start, end, cash)


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="us-rsi-william-notifier",
        description="US Stock RSI-Williams %R Notifier"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Monitor command
    subparsers.add_parser("monitor", help="Start the monitoring bot")

    # Bot command
    subparsers.add_parser("bot", help="Start the Telegram bot")

    # Ticker management
    subparsers.add_parser("list", help="List all tickers")
    subparsers.add_parser("count", help="Show ticker count")

    add_parser = subparsers.add_parser("add", help="Add a ticker")
    add_parser.add_argument("ticker", help="Ticker symbol")

    remove_parser = subparsers.add_parser("remove", help="Remove a ticker")
    remove_parser.add_argument("ticker", help="Ticker symbol")

    search_parser = subparsers.add_parser("search", help="Search tickers")
    search_parser.add_argument("keyword", help="Search keyword")

    # Scan command
    subparsers.add_parser("scan", help="Run immediate scan")

    # Backtest command
    backtest_parser = subparsers.add_parser("backtest", help="Run backtest")
    backtest_parser.add_argument("--start", default="2023-01-01", help="Start date (YYYY-MM-DD)")
    backtest_parser.add_argument("--end", default="2025-01-01", help="End date (YYYY-MM-DD)")
    backtest_parser.add_argument("--cash", type=float, default=1000, help="Initial cash per ticker")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "monitor":
        from .monitor import run_monitor
        asyncio.run(run_monitor())
    elif args.command == "bot":
        from .bot import run_bot
        asyncio.run(run_bot())
    elif args.command == "list":
        cmd_list()
    elif args.command == "count":
        cmd_count()
    elif args.command == "add":
        cmd_add(args.ticker)
    elif args.command == "remove":
        cmd_remove(args.ticker)
    elif args.command == "search":
        cmd_search(args.keyword)
    elif args.command == "scan":
        cmd_scan()
    elif args.command == "backtest":
        cmd_backtest(args.start, args.end, args.cash)


if __name__ == "__main__":
    main()
