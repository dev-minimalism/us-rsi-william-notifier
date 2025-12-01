"""Telegram bot for ticker management."""

import asyncio

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

from .config import TELEGRAM_TOKEN
from .tickers import load_tickers, add_ticker, remove_ticker, search_tickers, save_tickers, DEFAULT_TICKERS
from .scanner import scan_stocks, format_signal_message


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

❓ Help:
/help - Show this message

💡 Changes take effect in the next monitoring cycle
"""
    await update.message.reply_text(help_text)


async def run_bot() -> None:
    """Run the Telegram bot."""
    if not TELEGRAM_TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN not set!")
        print("Set it in your .env file")
        return

    print("🤖 Starting Telegram Bot...")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("add", cmd_add))
    app.add_handler(CommandHandler("remove", cmd_remove))
    app.add_handler(CommandHandler("list", cmd_list))
    app.add_handler(CommandHandler("search", cmd_search))
    app.add_handler(CommandHandler("count", cmd_count))
    app.add_handler(CommandHandler("scan", cmd_scan))
    app.add_handler(CommandHandler("reset", cmd_reset))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("start", cmd_help))

    print("✅ Bot is running!")
    print("Commands: /add, /remove, /list, /scan, /help")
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
