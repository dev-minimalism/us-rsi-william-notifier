"""Main stock monitoring loop."""

import asyncio
from datetime import datetime, timedelta

from .config import CHECK_INTERVAL, HEARTBEAT_INTERVAL, INDICATOR_PERIOD
from .logger import logger
from .market import get_market_status, get_status_emoji, MarketStatus
from .scanner import scan_stocks, format_signal_message
from .telegram import send_message
from .tickers import load_tickers


async def send_heartbeat(counter: int, status: MarketStatus) -> None:
    """Send periodic heartbeat message."""
    _, time_info, _ = get_market_status()
    emoji = get_status_emoji(status)

    if status == MarketStatus.PREMARKET:
        msg = f"{emoji} Heartbeat #{counter}: PREMARKET - Monitoring active\n{time_info}"
    elif status == MarketStatus.REGULAR:
        msg = f"{emoji} Heartbeat #{counter}: REGULAR HOURS - Monitoring active\n{time_info}"
    elif status == MarketStatus.AFTERHOURS:
        msg = f"{emoji} Heartbeat #{counter}: AFTERHOURS - Monitoring active\n{time_info}"
    elif status == MarketStatus.WEEKEND:
        msg = f"{emoji} Heartbeat #{counter}: WEEKEND - Standby mode\n{time_info}"
    else:
        msg = f"{emoji} Heartbeat #{counter}: MARKET CLOSED - Standby mode\n{time_info}"

    try:
        await send_message(msg)
        logger.info(f"Heartbeat #{counter} sent - Status: {status.value}")
    except Exception as e:
        logger.error(f"Failed to send heartbeat #{counter}: {e}")


async def run_monitor() -> None:
    """Run the main monitoring loop."""
    last_alert: dict[str, str] = {}
    heartbeat_counter = 0
    cycle_counter = 0

    tickers = load_tickers()

    is_trading, time_info, status = get_market_status()
    start_message = (
        f"🚀 Stock Monitor Started!\n"
        f"📊 Monitoring {len(tickers)} tickers\n"
        f"⏱️ Analysis: Every 30 minutes\n"
        f"💓 Heartbeat: Every 6 hours\n"
        f"{time_info}"
    )

    logger.info(f"Monitor started with {len(tickers)} tickers")
    await send_message(start_message)

    while True:
        try:
            cycle_counter += 1
            should_send_heartbeat = (cycle_counter % (HEARTBEAT_INTERVAL * 2) == 1)

            if should_send_heartbeat:
                heartbeat_counter += 1

            # Reload tickers each cycle
            tickers = load_tickers()

            is_trading, time_info, status = get_market_status()
            logger.info(f"[Cycle {cycle_counter}] {time_info}")

            if not tickers:
                logger.warning("No tickers to monitor!")
                if should_send_heartbeat:
                    await send_heartbeat(heartbeat_counter, status)
                await asyncio.sleep(CHECK_INTERVAL)
                continue

            analyzed_count = 0
            signal_count = 0

            if is_trading:
                logger.info(f"Market active ({status.value}) - Analyzing {len(tickers)} tickers...")

                result = await scan_stocks(tickers, INDICATOR_PERIOD)
                analyzed_count = result.analyzed_count
                signal_count = result.signal_count

                # Send buy signals
                for signal in result.buy_signals:
                    if last_alert.get(signal.ticker) != "buy":
                        message = (
                            f"🟢 [BUY SIGNAL] {signal.ticker} ({status.value})\n"
                            f"📅 Date: {signal.date}\n"
                            f"📊 Williams %R: {signal.williams_r:.2f}\n"
                            f"📊 RSI: {signal.rsi:.2f}\n"
                            f"💰 Price: ${signal.price:.2f}"
                        )
                        await send_message(message)
                        last_alert[signal.ticker] = "buy"
                        logger.info(f"BUY signal sent: {signal.ticker}")

                # Send sell signals
                for signal in result.sell_signals:
                    if last_alert.get(signal.ticker) != "sell":
                        message = (
                            f"🔴 [SELL SIGNAL] {signal.ticker} ({status.value})\n"
                            f"📅 Date: {signal.date}\n"
                            f"📊 Williams %R: {signal.williams_r:.2f}\n"
                            f"📊 RSI: {signal.rsi:.2f}\n"
                            f"💰 Price: ${signal.price:.2f}"
                        )
                        await send_message(message)
                        last_alert[signal.ticker] = "sell"
                        logger.info(f"SELL signal sent: {signal.ticker}")

                logger.info(f"Analysis done: {analyzed_count}/{len(tickers)}, {signal_count} signals")
            else:
                logger.info(f"Market closed ({status.value}) - Standby mode")

            # Heartbeat
            if should_send_heartbeat:
                if is_trading:
                    emoji = get_status_emoji(status)
                    enhanced_heartbeat = (
                        f"{emoji} Heartbeat #{heartbeat_counter}: {status.value}\n"
                        f"⏱️ Cycles: {cycle_counter}\n"
                        f"📊 Monitoring: {len(tickers)} tickers\n"
                        f"✔ Analyzed: {analyzed_count}/{len(tickers)}\n"
                        f"🎯 Signals: {signal_count}\n"
                        f"{time_info}"
                    )
                    await send_message(enhanced_heartbeat)
                else:
                    await send_heartbeat(heartbeat_counter, status)

        except Exception as e:
            logger.error(f"Error in main loop: {e}")
            try:
                await send_message(f"❌ Error in monitoring (cycle #{cycle_counter}): {str(e)}")
            except:
                pass

        next_check = (datetime.now() + timedelta(seconds=CHECK_INTERVAL)).strftime("%H:%M:%S")
        logger.info(f"Next check at {next_check}")
        await asyncio.sleep(CHECK_INTERVAL)
