"""Technical indicators calculation."""

import pandas as pd

from ..core.config import (
    BUY_WILLIAMS_THRESHOLD,
    SELL_WILLIAMS_THRESHOLD,
    BUY_RSI_THRESHOLD,
    SELL_RSI_THRESHOLD,
)


def calculate_williams_r(data: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate Williams %R indicator.

    Args:
        data: DataFrame with 'high', 'low', 'close' columns
        period: Lookback period (default: 14)

    Returns:
        Series with Williams %R values (-100 to 0)
    """
    high = data["high"].rolling(window=period).max()
    low = data["low"].rolling(window=period).min()
    close = data["close"]
    williams_r = -100 * ((high - close) / (high - low))
    return williams_r


def calculate_rsi(data: pd.DataFrame, period: int = 14) -> pd.Series:
    """Calculate RSI (Relative Strength Index).

    Args:
        data: DataFrame with 'close' column
        period: Lookback period (default: 14)

    Returns:
        Series with RSI values (0 to 100)
    """
    delta = data["close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def generate_signals(
    williams_r: pd.Series,
    rsi: pd.Series,
    buy_williams: float = BUY_WILLIAMS_THRESHOLD,
    sell_williams: float = SELL_WILLIAMS_THRESHOLD,
    buy_rsi: float = BUY_RSI_THRESHOLD,
    sell_rsi: float = SELL_RSI_THRESHOLD,
) -> tuple[pd.Series, pd.Series]:
    """Generate buy/sell signals based on indicators.

    Args:
        williams_r: Williams %R series
        rsi: RSI series
        buy_williams: Williams %R threshold for buy signal
        sell_williams: Williams %R threshold for sell signal
        buy_rsi: RSI threshold for buy signal
        sell_rsi: RSI threshold for sell signal

    Returns:
        Tuple of (buy_signals, sell_signals) boolean Series
    """
    buy_signals = (williams_r < buy_williams) & (rsi < buy_rsi)
    sell_signals = (williams_r > sell_williams) & (rsi > sell_rsi)
    return buy_signals, sell_signals
