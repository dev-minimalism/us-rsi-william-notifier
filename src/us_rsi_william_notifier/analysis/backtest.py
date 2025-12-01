"""Backtesting functionality."""

import warnings
from datetime import datetime
from pathlib import Path

import pandas as pd
from yahooquery import Ticker

from ..core.config import OUTPUT_DIR
from .indicators import calculate_williams_r, calculate_rsi
from ..core.logger import logger

warnings.simplefilter(action="ignore", category=FutureWarning)


def run_backtest(
    tickers: list[str],
    start_date: str,
    end_date: str,
    initial_cash: float = 1000,
    buy_threshold: float = -80,
    sell_threshold: float = -20,
) -> tuple[pd.DataFrame, dict]:
    """Run backtest on given tickers.

    Args:
        tickers: List of ticker symbols
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)
        initial_cash: Initial cash per ticker
        buy_threshold: Williams %R buy threshold
        sell_threshold: Williams %R sell threshold

    Returns:
        Tuple of (results DataFrame, summary dict)
    """
    results = []
    year_returns: dict[int, list[float]] = {}
    total_initial_cash = len(tickers) * initial_cash
    total_final_value = 0

    tickers_data = Ticker(tickers)

    for ticker in tickers:
        print(f"Processing {ticker}...")
        try:
            df = tickers_data.history(start=start_date, end=end_date, interval="1d")
        except Exception as e:
            print(f"Error downloading {ticker}: {e}")
            continue

        if isinstance(df, pd.DataFrame):
            df = df[df.index.get_level_values(0) == ticker].copy()
        else:
            print(f"No data for {ticker}. Skipping...")
            continue

        if df.empty:
            print(f"No data for {ticker}. Skipping...")
            continue

        df.reset_index(inplace=True)
        df.set_index("date", inplace=True)

        df["Williams %R"] = calculate_williams_r(df)
        df["RSI"] = calculate_rsi(df)

        buy_signals = (df["Williams %R"] < buy_threshold) & (df["RSI"] < 40)
        sell_signals = (df["Williams %R"] > sell_threshold) & (df["RSI"] > 70)

        cash = initial_cash
        position = 0
        year_initial_balance: dict[int, float] = {}
        year_final_balance: dict[int, float] = {}

        for i in range(len(df)):
            current_year = df.index[i].year
            close_price = df["close"].iloc[i].item()

            if current_year not in year_initial_balance:
                year_initial_balance[current_year] = cash + (
                    position * close_price if position > 0 else 0
                )

            if buy_signals.iloc[i] and cash > 0:
                position = cash / close_price
                cash = 0
                print(f"{df.index[i].strftime('%Y-%m-%d')} BUY {ticker} at {close_price:.2f}")

            if sell_signals.iloc[i] and position > 0:
                cash = position * close_price
                position = 0
                print(f"{df.index[i].strftime('%Y-%m-%d')} SELL {ticker} at {close_price:.2f}")

            year_final_balance[current_year] = cash + (
                position * close_price if position > 0 else 0
            )

        final_value = cash + (position * df["close"].iloc[-1].item() if position > 0 else 0)
        profit = final_value - initial_cash
        total_final_value += final_value

        results.append({
            "Ticker": ticker,
            "Initial Cash": initial_cash,
            "Final Value": final_value,
            "Profit": profit,
            "Profit (%)": (profit / initial_cash) * 100
        })

        for year in year_initial_balance:
            year_profit = year_final_balance[year] - year_initial_balance[year]
            year_return = (year_profit / year_initial_balance[year]) * 100
            if year not in year_returns:
                year_returns[year] = []
            year_returns[year].append(year_return)

    results_df = pd.DataFrame(results)
    total_profit = total_final_value - total_initial_cash
    total_return_rate = (total_profit / total_initial_cash) * 100 if total_initial_cash > 0 else 0

    start_dt = datetime.strptime(start_date, "%Y-%m-%d")
    end_dt = datetime.strptime(end_date, "%Y-%m-%d")
    years = (end_dt - start_dt).days / 365.25
    annualized_return = ((1 + total_return_rate / 100) ** (1 / years) - 1) * 100 if years > 0 else 0

    year_avg_returns = {
        year: sum(returns) / len(returns)
        for year, returns in year_returns.items()
    }

    summary = {
        "total_initial_cash": total_initial_cash,
        "total_final_value": total_final_value,
        "total_profit": total_profit,
        "total_return_rate": total_return_rate,
        "annualized_return": annualized_return,
        "year_avg_returns": year_avg_returns,
    }

    return results_df, summary


def save_backtest_results(
    results_df: pd.DataFrame,
    summary: dict,
    tickers: list[str],
    start_date: str,
    end_date: str,
    initial_cash: float,
) -> tuple[Path, Path]:
    """Save backtest results to files.

    Returns:
        Tuple of (csv_path, txt_path)
    """
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # CSV file
    csv_path = OUTPUT_DIR / f"backtest_{timestamp}.csv"
    results_df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    # Summary text file
    txt_path = OUTPUT_DIR / f"backtest_summary_{timestamp}.txt"
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("=== Backtest Summary ===\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        f.write(f"Period: {start_date} ~ {end_date}\n")
        f.write(f"Tickers: {len(tickers)}\n")
        f.write(f"Initial Cash per Ticker: ${initial_cash:,.0f}\n\n")
        f.write("=== Performance ===\n")
        f.write(f"Total Initial: ${summary['total_initial_cash']:,.0f}\n")
        f.write(f"Total Final: ${summary['total_final_value']:,.2f}\n")
        f.write(f"Total Profit: ${summary['total_profit']:,.2f}\n")
        f.write(f"Total Return: {summary['total_return_rate']:.2f}%\n")
        f.write(f"Annualized Return: {summary['annualized_return']:.2f}%\n\n")
        f.write("=== Yearly Returns ===\n")
        for year, ret in sorted(summary["year_avg_returns"].items()):
            f.write(f"{year}: {ret:.2f}%\n")

    print(f"Results saved: {csv_path}")
    print(f"Summary saved: {txt_path}")

    return csv_path, txt_path
