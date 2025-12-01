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
stock-notifier monitor

# Or run as module
python -m stock_notifier monitor

# Ticker management
stock-notifier list              # Show all tickers
stock-notifier add TSLA          # Add ticker
stock-notifier remove TSLA       # Remove ticker
stock-notifier search AAPL       # Search tickers
stock-notifier count             # Show count

# Immediate scan
stock-notifier scan

# Backtest
stock-notifier backtest --start 2023-01-01 --end 2025-01-01 --cash 1000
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
├── src/stock_notifier/    # Main package
│   ├── cli.py             # CLI interface
│   ├── monitor.py         # Monitoring loop
│   ├── scanner.py         # Stock scanning
│   ├── indicators.py      # RSI, Williams %R
│   ├── telegram.py        # Telegram messaging
│   ├── tickers.py         # Ticker management
│   ├── market.py          # Market hours
│   ├── backtest.py        # Backtesting
│   └── bot.py             # Telegram bot
├── data/                  # Ticker data
├── pyproject.toml         # Package config
└── .env.example           # Environment template
```

## License

MIT
