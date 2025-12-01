# US Stock RSI-Williams %R Notifier

[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

미국 주식에 대해 RSI + Williams %R 지표를 기반으로 매수/매도 신호를 텔레그램으로 알려주는 봇

## Features

- **실시간 모니터링**: 30분 간격으로 70+ 종목 분석
- **동적 티커 관리**: 런타임에 종목 추가/삭제 가능
- **텔레그램 알림**: 매수/매도 신호 즉시 알림
- **백테스팅**: 전략 성과 검증 기능
- **시장 시간 인식**: 프리마켓, 정규장, 애프터마켓, 주말 자동 감지
- **라이브러리로 사용 가능**: 다른 프로젝트에서 import하여 사용

## Installation

```bash
# Clone repository
git clone https://github.com/dev-minimalism/us-rsi-william-notifier.git
cd us-rsi-william-notifier

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install package
pip install -e .

# Or with backtest support (Excel export)
pip install -e ".[backtest]"
```

## Configuration

```bash
# Copy example and edit
cp .env.example .env
```

`.env` 파일:
```
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### Telegram Bot Setup

1. 텔레그램에서 @BotFather 검색
2. `/newbot` 명령어로 새 봇 생성
3. 받은 토큰을 `.env` 파일에 설정

## Usage

### CLI Commands

```bash
# Start monitoring
us-rsi-william-notifier monitor

# Or run as module
python -m us_rsi_william_notifier monitor

# Ticker management
us-rsi-william-notifier list              # Show all tickers
us-rsi-william-notifier add TSLA          # Add ticker
us-rsi-william-notifier remove TSLA       # Remove ticker
us-rsi-william-notifier search AAPL       # Search tickers
us-rsi-william-notifier count             # Show count

# Immediate scan
us-rsi-william-notifier scan

# Backtest
us-rsi-william-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000
```

### Using as a Library

```python
from us_rsi_william_notifier import (
    calculate_rsi,
    calculate_williams_r,
    generate_signals,
    scan_stocks,
    load_tickers,
    get_market_status,
    MarketStatus,
)

# Check market status
is_open, info, status = get_market_status()
print(f"Market is {'open' if is_open else 'closed'}: {status}")

# Calculate indicators
import pandas as pd
data = pd.DataFrame({'high': [...], 'low': [...], 'close': [...]})
rsi = calculate_rsi(data)
williams_r = calculate_williams_r(data)
buy_signals, sell_signals = generate_signals(williams_r, rsi)
```

### Telegram Bot Commands

- `/add TICKER` - 티커 추가 (예: `/add TSLA`)
- `/remove TICKER` - 티커 삭제
- `/list` - 모니터링 중인 티커 목록
- `/scan` - 즉시 스캔 실행
- `/reset` - 기본 티커로 초기화
- `/help` - 도움말

## Trading Strategy

**매수 신호 (Buy Signal)**
- Williams %R < -80 (과매도)
- RSI < 30 (과매도)

**매도 신호 (Sell Signal)**
- Williams %R > -20 (과매수)
- RSI > 70 (과매수)

## Backtest Results

기간: 2022-01-05 ~ 2025-01-05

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

## Project Structure

```
us-rsi-william-notifier/
├── src/us_rsi_william_notifier/  # Main package
│   ├── __init__.py               # Public API exports
│   ├── cli.py                    # CLI interface
│   ├── monitor.py                # Monitoring loop
│   ├── scanner.py                # Stock scanning
│   ├── indicators.py             # RSI, Williams %R
│   ├── telegram.py               # Telegram messaging
│   ├── tickers.py                # Ticker management
│   ├── market.py                 # Market hours
│   ├── backtest.py               # Backtesting
│   └── bot.py                    # Telegram bot
├── data/                         # Ticker data
├── pyproject.toml                # Package config
└── .env.example                  # Environment template
```

## License

MIT
