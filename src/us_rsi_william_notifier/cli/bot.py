"""Telegram bot for ticker management."""

import asyncio

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, filters

from ..core import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID
from ..data import load_tickers, add_ticker, remove_ticker, search_tickers, save_tickers, DEFAULT_TICKERS
from ..analysis import scan_stocks, format_signal_message
from ..core.config import PAPER_TRADING_INITIAL_CASH
from ..database import (
    get_portfolio_summary,
    get_open_positions,
    get_trades,
    get_trade_statistics,
    update_positions_value,
    reset_database,
)


async def cmd_add(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add ticker command."""
    if not context.args:
        await update.message.reply_text("❌ Usage: /add TICKER\nExample: /add TSLA")
        return

    ticker = context.args[0].upper()
    await update.message.reply_text(f"🔍 Validating {ticker}...")

    success, message = add_ticker(ticker)
    await update.message.reply_text(f"{'✅' if success else '❌'} {message}")


async def cmd_remove(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Remove ticker command."""
    if not context.args:
        await update.message.reply_text("❌ Usage: /remove TICKER\nExample: /remove TSLA")
        return

    ticker = context.args[0].upper()
    success, message = remove_ticker(ticker)
    await update.message.reply_text(f"{'✅' if success else '❌'} {message}")


async def cmd_list(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """List tickers command."""
    tickers = load_tickers()

    if not tickers:
        await update.message.reply_text("📭 No tickers in monitoring list")
        return

    sorted_tickers = sorted(tickers)
    chunk_size = 30

    for i in range(0, len(sorted_tickers), chunk_size):
        chunk = sorted_tickers[i:i + chunk_size]

        if i == 0:
            message = f"📊 Monitoring {len(tickers)} tickers:\n\n"
        else:
            message = f"📊 Continued ({i+1}-{min(i+chunk_size, len(tickers))}):\n\n"

        for j in range(0, len(chunk), 5):
            line = chunk[j:j + 5]
            message += ", ".join(line) + "\n"

        await update.message.reply_text(message)
        await asyncio.sleep(0.5)


async def cmd_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Search tickers command."""
    if not context.args:
        await update.message.reply_text("❌ Usage: /search KEYWORD\nExample: /search AAPL")
        return

    keyword = context.args[0].upper()
    matches = search_tickers(keyword)

    if matches:
        await update.message.reply_text(
            f"🔍 Found {len(matches)} ticker(s) matching '{keyword}':\n\n" + ", ".join(matches)
        )
    else:
        await update.message.reply_text(f"❌ No tickers found matching '{keyword}'")


async def cmd_count(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Count tickers command."""
    tickers = load_tickers()
    await update.message.reply_text(
        f"📊 Currently monitoring {len(tickers)} ticker(s)\n\nUse /list to see all tickers"
    )


async def cmd_scan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Scan command."""
    tickers = load_tickers()

    if not tickers:
        await update.message.reply_text("❌ No tickers to scan")
        return

    await update.message.reply_text(
        f"🔍 Starting scan...\n📊 Analyzing {len(tickers)} tickers\n\n⏳ Please wait..."
    )

    try:
        result = await scan_stocks(tickers)

        summary = (
            f"✅ Scan completed!\n\n"
            f"📊 Analyzed: {result.analyzed_count}/{len(tickers)}\n"
            f"🎯 Signals: {result.signal_count}\n"
            f"  🟢 Buy: {len(result.buy_signals)}\n"
            f"  🔴 Sell: {len(result.sell_signals)}"
        )

        if result.errors:
            summary += f"\n⚠️ Errors: {len(result.errors)}"

        await update.message.reply_text(summary)

        if result.buy_signals:
            await update.message.reply_text("━━━━━ 🟢 BUY SIGNALS ━━━━━")
            for signal in result.buy_signals:
                await update.message.reply_text(format_signal_message(signal))
                await asyncio.sleep(0.5)

        if result.sell_signals:
            await update.message.reply_text("━━━━━ 🔴 SELL SIGNALS ━━━━━")
            for signal in result.sell_signals:
                await update.message.reply_text(format_signal_message(signal))
                await asyncio.sleep(0.5)

        if result.signal_count == 0:
            await update.message.reply_text("ℹ️ No trading signals detected.")

    except Exception as e:
        await update.message.reply_text(f"❌ Error during scan: {str(e)}")


async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reset to default tickers."""
    if save_tickers(DEFAULT_TICKERS.copy()):
        await update.message.reply_text(
            f"✅ Reset to {len(DEFAULT_TICKERS)} default tickers"
        )
    else:
        await update.message.reply_text("❌ Failed to reset tickers")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show paper trading portfolio status."""
    try:
        summary = get_portfolio_summary()
        positions = get_open_positions()
        position_values = update_positions_value()

        pnl_emoji = "📈" if summary.total_pnl >= 0 else "📉"

        msg = (
            f"📊 *PAPER TRADING STATUS*\n"
            f"{'─' * 25}\n\n"
            f"💵 Cash: ${summary.cash_balance:,.2f}\n"
            f"📈 Positions: ${summary.positions_value:,.2f}\n"
            f"💰 Total: ${summary.total_value:,.2f}\n\n"
            f"{pnl_emoji} P&L: ${summary.total_pnl:+,.2f} ({summary.total_pnl_pct:+.2f}%)\n\n"
            f"📊 Trades: {summary.total_trades}\n"
            f"📂 Positions: {summary.open_positions_count}"
        )

        if positions:
            msg += f"\n\n{'─' * 25}\n📂 *OPEN POSITIONS*\n"
            for pos in positions:
                values = position_values.get(pos.ticker, {})
                pnl = values.get("unrealized_pnl", 0)
                pnl_pct = values.get("unrealized_pnl_pct", 0)
                emoji = "🟢" if pnl >= 0 else "🔴"
                msg += f"\n{emoji} {pos.ticker}: ${pnl:+,.2f} ({pnl_pct:+.1f}%)"

        await update.message.reply_text(msg, parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")


async def cmd_trades(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show recent trade history."""
    try:
        limit = 10
        if context.args:
            try:
                limit = min(int(context.args[0]), 20)
            except ValueError:
                pass

        trades = get_trades(limit=limit)

        if not trades:
            await update.message.reply_text("📭 No trades recorded yet")
            return

        msg = f"📜 *RECENT TRADES* (last {len(trades)})\n{'─' * 25}\n"

        for trade in trades:
            emoji = "🟢" if trade.trade_type == "BUY" else "🔴"
            date_str = trade.executed_at.strftime("%m/%d")
            pnl_str = ""
            if trade.profit_loss is not None:
                pnl_str = f" → ${float(trade.profit_loss):+,.2f}"

            msg += f"\n{emoji} {date_str} {trade.ticker} {float(trade.quantity):.2f}@${float(trade.price):.2f}{pnl_str}"

        await update.message.reply_text(msg, parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show trade statistics."""
    try:
        stats = get_trade_statistics()

        msg = (
            f"📊 *TRADE STATISTICS*\n"
            f"{'─' * 25}\n\n"
            f"📈 *Trades*\n"
            f"  Total: {stats.total_trades}\n"
            f"  Buy: {stats.buy_trades} | Sell: {stats.sell_trades}\n\n"
            f"🎯 *Performance*\n"
            f"  Win: {stats.winning_trades} | Loss: {stats.losing_trades}\n"
            f"  Win Rate: {stats.win_rate:.1f}%\n\n"
            f"💰 *Profit/Loss*\n"
            f"  Net P&L: ${stats.net_pnl:+,.2f}\n"
            f"  Profit: ${stats.total_profit:+,.2f}\n"
            f"  Loss: ${stats.total_loss:+,.2f}\n\n"
            f"📊 *Averages*\n"
            f"  Avg Profit: ${stats.avg_profit:+,.2f}\n"
            f"  Avg Loss: ${stats.avg_loss:+,.2f}\n"
            f"  Best: ${stats.largest_profit:+,.2f}\n"
            f"  Worst: ${stats.largest_loss:+,.2f}"
        )

        await update.message.reply_text(msg, parse_mode="Markdown")

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)}")


# Confirmation state for /init command
_init_pending: dict[int, bool] = {}


async def cmd_init(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Reset and initialize paper trading."""
    user_id = update.effective_user.id

    # Check if confirmation is pending
    if context.args and context.args[0].lower() == "confirm":
        if _init_pending.get(user_id):
            try:
                cash = PAPER_TRADING_INITIAL_CASH
                if len(context.args) > 1:
                    try:
                        cash = float(context.args[1])
                    except ValueError:
                        pass

                reset_database(cash)
                _init_pending[user_id] = False

                await update.message.reply_text(
                    f"✅ Paper trading initialized!\n\n"
                    f"💰 Starting cash: ${cash:,.2f}\n"
                    f"📊 All previous data cleared."
                )
            except Exception as e:
                await update.message.reply_text(f"❌ Error: {str(e)}")
        else:
            await update.message.reply_text("❌ No pending initialization. Use /init first.")
        return

    # Set pending state and ask for confirmation
    _init_pending[user_id] = True
    await update.message.reply_text(
        f"⚠️ *WARNING*\n\n"
        f"This will DELETE all paper trading data:\n"
        f"• All trades\n"
        f"• All positions\n"
        f"• All statistics\n\n"
        f"New balance: ${PAPER_TRADING_INITIAL_CASH:,.2f}\n\n"
        f"To confirm, type:\n"
        f"`/init confirm`\n\n"
        f"Or `/init confirm 50000` for custom amount",
        parse_mode="Markdown"
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Help command."""
    help_text = """
📖 Stock Notifier Bot

➕ Ticker Management:
/add TICKER - Add a ticker
/remove TICKER - Remove a ticker
/list - Show all tickers
/count - Show ticker count
/search KEYWORD - Search tickers
/reset - Reset to default tickers

🔍 Scanning:
/scan - Run immediate analysis

💰 Paper Trading:
/status - Portfolio status
/trades [N] - Recent trades (default 10)
/stats - Trade statistics
/init - Reset & initialize (requires confirm)

❓ Help:
/help - Show this message
"""
    await update.message.reply_text(help_text)


async def run_bot() -> None:
    """Run the Telegram bot."""
    if not TELEGRAM_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not set!")
        print("Set it in your .env file")
        return

    # Only the configured chat may run commands; updates from other chats are ignored.
    try:
        allowed_chat_id = int(TELEGRAM_CHAT_ID)
    except (TypeError, ValueError):
        print("❌ TELEGRAM_CHAT_ID must be set to a numeric chat ID!")
        print("Set it in your .env file")
        return

    print("🤖 Starting Telegram Bot...")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    allowed_chat = filters.Chat(chat_id=allowed_chat_id)
    commands = {
        "add": cmd_add,
        "remove": cmd_remove,
        "list": cmd_list,
        "search": cmd_search,
        "count": cmd_count,
        "scan": cmd_scan,
        "reset": cmd_reset,
        "status": cmd_status,
        "trades": cmd_trades,
        "stats": cmd_stats,
        "init": cmd_init,
        "help": cmd_help,
        "start": cmd_help,
    }
    for command, callback in commands.items():
        app.add_handler(CommandHandler(command, callback, filters=allowed_chat))

    print("✅ Bot is running!")
    print("Commands: /add, /remove, /list, /scan, /status, /trades, /stats, /help")
    print("Press Ctrl+C to stop")

    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)

    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\n👋 Stopping bot...")
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()
