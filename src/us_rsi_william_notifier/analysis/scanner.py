"""Stock scanning functionality."""

import asyncio
from dataclasses import dataclass
from typing import Optional

from yahooquery import Ticker

from .indicators import calculate_rsi, calculate_williams_r, generate_signals
from ..core.logger import logger
from ..core.config import INDICATOR_PERIOD, BATCH_SIZE, BATCH_DELAY


@dataclass
class Signal:
    """Trading signal data."""
    ticker: str
    date: str
    williams_r: float
    rsi: float
    price: float
    signal_type: str  # "BUY" or "SELL"


@dataclass
class ScanResult:
    """Stock scan result."""
    analyzed_count: int
    signal_count: int
    buy_signals: list[Signal]
    sell_signals: list[Signal]
    errors: list[str]


async def fetch_data_with_retry(
    tickers: list[str],
    max_retries: int = 3,
    base_delay: int = 5
) -> Optional[any]:
    """Fetch stock data with retry logic for rate limiting."""
    for attempt in range(max_retries):
        try:
            logger.info(f"Fetching data for {len(tickers)} tickers (attempt {attempt + 1})")
            tickers_obj = Ticker(tickers)
            df = tickers_obj.history(period="3mo", interval="1d")

            if not df.empty:
                return df
            logger.warning(f"Empty dataframe (attempt {attempt + 1})")

        except Exception as e:
            error_msg = str(e)
            if "429" in error_msg or "too many" in error_msg.lower():
                wait_time = base_delay * (2 ** attempt)
                logger.warning(f"Rate limit hit. Waiting {wait_time}s...")
                await asyncio.sleep(wait_time)
            else:
                logger.error(f"Fetch error (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(base_delay)

    return None


async def scan_stocks(
    tickers: list[str],
    period: int = INDICATOR_PERIOD
) -> ScanResult:
    """Scan stocks for buy/sell signals.

    Args:
        tickers: List of ticker symbols
        period: Indicator calculation period

    Returns:
        ScanResult with signals and statistics
    """
    if not tickers:
        logger.warning("No tickers to scan")
        return ScanResult(0, 0, [], [], [])

    logger.info(f"Starting scan for {len(tickers)} tickers...")

    analyzed_count = 0
    buy_signals = []
    sell_signals = []
    errors = []

    # Process in batches
    for batch_idx in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[batch_idx:batch_idx + BATCH_SIZE]
        batch_num = (batch_idx // BATCH_SIZE) + 1
        total_batches = (len(tickers) + BATCH_SIZE - 1) // BATCH_SIZE

        logger.info(f"Processing batch {batch_num}/{total_batches}")

        df = await fetch_data_with_retry(batch)

        if df is None or df.empty:
            errors.append(f"Batch {batch_num}: No data")
            if batch_idx + BATCH_SIZE < len(tickers):
                await asyncio.sleep(BATCH_DELAY)
            continue

        # Analyze each ticker
        for ticker in batch:
            try:
                stock_data = df[df.index.get_level_values(0) == ticker].copy()

                if stock_data.empty:
                    errors.append(f"{ticker}: No data")
                    continue

                stock_data.reset_index(inplace=True)
                stock_data.set_index("date", inplace=True)

                stock_data["Williams %R"] = calculate_williams_r(stock_data, period)
                stock_data["RSI"] = calculate_rsi(stock_data, period)

                if stock_data[["Williams %R", "RSI"]].isna().all(axis=None):
                    errors.append(f"{ticker}: Invalid indicators")
                    continue

                analyzed_count += 1

                buy_signal_series, sell_signal_series = generate_signals(
                    stock_data["Williams %R"], stock_data["RSI"]
                )

                latest_date = stock_data.index[-1]
                williams_r = stock_data.loc[latest_date, "Williams %R"]
                rsi = stock_data.loc[latest_date, "RSI"]
                price = stock_data.loc[latest_date, "close"]

                if buy_signal_series.iloc[-1]:
                    buy_signals.append(Signal(
                        ticker=ticker,
                        date=latest_date.strftime("%Y-%m-%d"),
                        williams_r=williams_r,
                        rsi=rsi,
                        price=price,
                        signal_type="BUY"
                    ))
                    logger.info(f"BUY signal: {ticker}")

                if sell_signal_series.iloc[-1]:
                    sell_signals.append(Signal(
                        ticker=ticker,
                        date=latest_date.strftime("%Y-%m-%d"),
                        williams_r=williams_r,
                        rsi=rsi,
                        price=price,
                        signal_type="SELL"
                    ))
                    logger.info(f"SELL signal: {ticker}")

            except Exception as e:
                logger.error(f"Error processing {ticker}: {e}")
                errors.append(f"{ticker}: {str(e)}")

        if batch_idx + BATCH_SIZE < len(tickers):
            await asyncio.sleep(BATCH_DELAY)

    signal_count = len(buy_signals) + len(sell_signals)
    logger.info(f"Scan completed: {analyzed_count}/{len(tickers)} analyzed, {signal_count} signals")

    return ScanResult(
        analyzed_count=analyzed_count,
        signal_count=signal_count,
        buy_signals=buy_signals,
        sell_signals=sell_signals,
        errors=errors
    )


def format_signal_message(signal: Signal) -> str:
    """Format signal for display."""
    emoji = "🟢" if signal.signal_type == "BUY" else "🔴"
    return (
        f"{emoji} [{signal.signal_type} SIGNAL] {signal.ticker}\n"
        f"📅 Date: {signal.date}\n"
        f"📊 Williams %R: {signal.williams_r:.2f}\n"
        f"📊 RSI: {signal.rsi:.2f}\n"
        f"💰 Price: ${signal.price:.2f}"
    )
