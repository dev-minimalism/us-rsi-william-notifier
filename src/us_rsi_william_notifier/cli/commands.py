"""Command-line interface."""

import argparse
import asyncio
import sys

from ..data import load_tickers, add_ticker, remove_ticker, search_tickers
from ..analysis import scan_stocks, format_signal_message, run_backtest, save_backtest_results
from ..core.config import PAPER_TRADING_INITIAL_CASH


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


# ============================================
# Paper Trading Commands
# ============================================

def cmd_paper_init(cash: float) -> None:
    """Initialize paper trading database."""
    from ..database import init_database

    print(f"🔧 Initializing paper trading database...")
    print(f"💰 Initial cash: ${cash:,.2f}")

    try:
        init_database(cash)
        print("✅ Database initialized successfully!")
    except Exception as e:
        print(f"❌ Failed to initialize database: {e}")


def cmd_paper_reset(cash: float) -> None:
    """Reset paper trading (clear all data)."""
    from ..database import reset_database

    confirm = input("⚠️ This will delete all paper trading data. Are you sure? (yes/no): ")
    if confirm.lower() != "yes":
        print("❌ Reset cancelled")
        return

    try:
        reset_database(cash)
        print(f"✅ Paper trading reset. New balance: ${cash:,.2f}")
    except Exception as e:
        print(f"❌ Failed to reset: {e}")


def cmd_paper_status() -> None:
    """Show paper trading portfolio status."""
    from ..database import get_portfolio_summary, get_open_positions, update_positions_value

    try:
        summary = get_portfolio_summary()
        positions = get_open_positions()
        position_values = update_positions_value()

        print("\n" + "=" * 60)
        print("📊 PAPER TRADING PORTFOLIO STATUS")
        print("=" * 60)

        print(f"\n💵 Cash Balance:      ${summary.cash_balance:>15,.2f}")
        print(f"📈 Positions Value:   ${summary.positions_value:>15,.2f}")
        print(f"💰 Total Value:       ${summary.total_value:>15,.2f}")
        print(f"🏦 Initial Cash:      ${summary.initial_cash:>15,.2f}")

        pnl_emoji = "📈" if summary.total_pnl >= 0 else "📉"
        print(f"\n{pnl_emoji} Total P&L:          ${summary.total_pnl:>+15,.2f} ({summary.total_pnl_pct:+.2f}%)")

        print(f"\n📊 Total Trades:      {summary.total_trades}")
        print(f"📂 Open Positions:    {summary.open_positions_count}")

        if positions:
            print("\n" + "-" * 60)
            print("📂 OPEN POSITIONS")
            print("-" * 60)
            print(f"{'Ticker':<8} {'Qty':>10} {'Avg Price':>12} {'Current':>12} {'P&L':>15}")
            print("-" * 60)

            for pos in positions:
                values = position_values.get(pos.ticker, {})
                current = values.get("current_price", float(pos.avg_price))
                pnl = values.get("unrealized_pnl", 0)
                pnl_pct = values.get("unrealized_pnl_pct", 0)

                print(
                    f"{pos.ticker:<8} "
                    f"{float(pos.quantity):>10.2f} "
                    f"${float(pos.avg_price):>10.2f} "
                    f"${current:>10.2f} "
                    f"${pnl:>+10.2f} ({pnl_pct:+.1f}%)"
                )

        print("=" * 60)

    except Exception as e:
        print(f"❌ Error: {e}")


def cmd_paper_trades(limit: int) -> None:
    """Show trade history."""
    from ..database import get_trades

    try:
        trades = get_trades(limit=limit)

        if not trades:
            print("📭 No trades recorded yet")
            return

        print("\n" + "=" * 80)
        print("📜 TRADE HISTORY")
        print("=" * 80)
        print(f"{'Date':<12} {'Type':<6} {'Ticker':<8} {'Qty':>10} {'Price':>10} {'P&L':>12}")
        print("-" * 80)

        for trade in trades:
            pnl_str = ""
            if trade.profit_loss is not None:
                pnl_str = f"${float(trade.profit_loss):+.2f}"

            print(
                f"{trade.executed_at.strftime('%Y-%m-%d'):<12} "
                f"{trade.trade_type:<6} "
                f"{trade.ticker:<8} "
                f"{float(trade.quantity):>10.2f} "
                f"${float(trade.price):>8.2f} "
                f"{pnl_str:>12}"
            )

        print("=" * 80)

    except Exception as e:
        print(f"❌ Error: {e}")


def cmd_paper_stats() -> None:
    """Show trade statistics."""
    from ..database import get_trade_statistics

    try:
        stats = get_trade_statistics()

        print("\n" + "=" * 50)
        print("📊 TRADE STATISTICS")
        print("=" * 50)

        print(f"\n📈 Trade Counts:")
        print(f"   Total Trades:     {stats.total_trades}")
        print(f"   Buy Trades:       {stats.buy_trades}")
        print(f"   Sell Trades:      {stats.sell_trades}")

        print(f"\n🎯 Performance:")
        print(f"   Winning Trades:   {stats.winning_trades}")
        print(f"   Losing Trades:    {stats.losing_trades}")
        print(f"   Win Rate:         {stats.win_rate:.1f}%")

        print(f"\n💰 Profit/Loss:")
        print(f"   Total Profit:     ${stats.total_profit:>+,.2f}")
        print(f"   Total Loss:       ${stats.total_loss:>+,.2f}")
        print(f"   Net P&L:          ${stats.net_pnl:>+,.2f}")

        print(f"\n📊 Averages:")
        print(f"   Avg Profit:       ${stats.avg_profit:>+,.2f}")
        print(f"   Avg Loss:         ${stats.avg_loss:>+,.2f}")
        print(f"   Largest Profit:   ${stats.largest_profit:>+,.2f}")
        print(f"   Largest Loss:     ${stats.largest_loss:>+,.2f}")

        print("=" * 50)

    except Exception as e:
        print(f"❌ Error: {e}")


def cmd_paper_buy(ticker: str, amount: float) -> None:
    """Execute paper buy order."""
    from ..database import record_trade
    from ..database.paper_trading import get_current_price

    ticker = ticker.upper()
    print(f"🔍 Getting current price for {ticker}...")

    price = get_current_price(ticker)
    if not price:
        print(f"❌ Could not get price for {ticker}")
        return

    quantity = amount / price
    print(f"📊 Current price: ${price:.2f}")
    print(f"📊 Shares to buy: {quantity:.4f}")

    try:
        trade_id = record_trade(
            ticker=ticker,
            trade_type="BUY",
            quantity=quantity,
            price=price,
            signal_type="MANUAL",
            notes="Manual buy order via CLI",
        )

        if trade_id:
            print(f"✅ BUY executed: {quantity:.4f} {ticker} @ ${price:.2f}")
            print(f"   Total: ${amount:.2f}")
        else:
            print("❌ Trade failed (insufficient cash?)")

    except Exception as e:
        print(f"❌ Error: {e}")


def cmd_paper_sell(ticker: str, quantity: float = None) -> None:
    """Execute paper sell order."""
    from ..database import record_trade, get_position_by_ticker
    from ..database.paper_trading import get_current_price

    ticker = ticker.upper()

    position = get_position_by_ticker(ticker)
    if not position:
        print(f"❌ No position found for {ticker}")
        return

    if quantity is None:
        quantity = float(position.quantity)

    if quantity > float(position.quantity):
        print(f"❌ Not enough shares. Have: {position.quantity}, trying to sell: {quantity}")
        return

    print(f"🔍 Getting current price for {ticker}...")
    price = get_current_price(ticker)
    if not price:
        print(f"❌ Could not get price for {ticker}")
        return

    print(f"📊 Current price: ${price:.2f}")
    print(f"📊 Shares to sell: {quantity:.4f}")

    try:
        trade_id = record_trade(
            ticker=ticker,
            trade_type="SELL",
            quantity=quantity,
            price=price,
            signal_type="MANUAL",
            notes="Manual sell order via CLI",
        )

        if trade_id:
            total = quantity * price
            print(f"✅ SELL executed: {quantity:.4f} {ticker} @ ${price:.2f}")
            print(f"   Total: ${total:.2f}")
        else:
            print("❌ Trade failed")

    except Exception as e:
        print(f"❌ Error: {e}")


def cmd_paper_execute() -> None:
    """Scan and execute paper trades based on signals."""
    from ..database import execute_signals

    tickers = load_tickers()

    if not tickers:
        print("❌ No tickers to scan")
        return

    print(f"🔍 Scanning {len(tickers)} tickers for signals...")

    result = asyncio.run(scan_stocks(tickers))

    print(f"\n📊 Scan Results:")
    print(f"   Analyzed: {result.analyzed_count}/{len(tickers)}")
    print(f"   Buy Signals: {len(result.buy_signals)}")
    print(f"   Sell Signals: {len(result.sell_signals)}")

    if not result.buy_signals and not result.sell_signals:
        print("\nℹ️ No signals to execute")
        return

    print("\n🚀 Executing paper trades...")

    exec_result = execute_signals(result.buy_signals, result.sell_signals)

    print(f"\n✅ Execution Complete:")
    print(f"   Buy Executed:  {exec_result['buy_executed']}")
    print(f"   Buy Skipped:   {exec_result['buy_skipped']}")
    print(f"   Sell Executed: {exec_result['sell_executed']}")
    print(f"   Sell Skipped:  {exec_result['sell_skipped']}")

    if exec_result["errors"]:
        print(f"\n⚠️ Errors:")
        for err in exec_result["errors"]:
            print(f"   {err}")


def main() -> None:
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="us-rsi-william-notifier",
        description="US Stock RSI-Williams %R Notifier"
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Start command (monitor + bot)
    subparsers.add_parser("start", help="Start monitor and bot together")

    # Monitor command
    subparsers.add_parser("monitor", help="Start the monitoring only")

    # Bot command
    subparsers.add_parser("bot", help="Start the Telegram bot only")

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

    # Paper trading commands
    paper_parser = subparsers.add_parser("paper", help="Paper trading commands")
    paper_subparsers = paper_parser.add_subparsers(dest="paper_command", help="Paper trading actions")

    # paper init
    paper_init = paper_subparsers.add_parser("init", help="Initialize paper trading")
    paper_init.add_argument("--cash", type=float, default=PAPER_TRADING_INITIAL_CASH,
                           help=f"Initial cash (default: ${PAPER_TRADING_INITIAL_CASH:,.0f})")

    # paper reset
    paper_reset = paper_subparsers.add_parser("reset", help="Reset paper trading data")
    paper_reset.add_argument("--cash", type=float, default=PAPER_TRADING_INITIAL_CASH,
                            help="New initial cash")

    # paper status
    paper_subparsers.add_parser("status", help="Show portfolio status")

    # paper trades
    paper_trades = paper_subparsers.add_parser("trades", help="Show trade history")
    paper_trades.add_argument("--limit", type=int, default=20, help="Number of trades to show")

    # paper stats
    paper_subparsers.add_parser("stats", help="Show trade statistics")

    # paper buy
    paper_buy = paper_subparsers.add_parser("buy", help="Execute paper buy order")
    paper_buy.add_argument("ticker", help="Ticker symbol")
    paper_buy.add_argument("amount", type=float, help="Dollar amount to invest")

    # paper sell
    paper_sell = paper_subparsers.add_parser("sell", help="Execute paper sell order")
    paper_sell.add_argument("ticker", help="Ticker symbol")
    paper_sell.add_argument("--quantity", type=float, help="Shares to sell (default: all)")

    # paper execute
    paper_subparsers.add_parser("execute", help="Scan and execute trades based on signals")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "start":
        from .monitor import run_monitor
        from .bot import run_bot

        async def run_all():
            print("🚀 Starting monitor + bot together...")
            await asyncio.gather(run_monitor(), run_bot())

        asyncio.run(run_all())
    elif args.command == "monitor":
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
    elif args.command == "paper":
        if args.paper_command is None:
            paper_parser.print_help()
        elif args.paper_command == "init":
            cmd_paper_init(args.cash)
        elif args.paper_command == "reset":
            cmd_paper_reset(args.cash)
        elif args.paper_command == "status":
            cmd_paper_status()
        elif args.paper_command == "trades":
            cmd_paper_trades(args.limit)
        elif args.paper_command == "stats":
            cmd_paper_stats()
        elif args.paper_command == "buy":
            cmd_paper_buy(args.ticker, args.amount)
        elif args.paper_command == "sell":
            cmd_paper_sell(args.ticker, args.quantity)
        elif args.paper_command == "execute":
            cmd_paper_execute()


if __name__ == "__main__":
    main()
