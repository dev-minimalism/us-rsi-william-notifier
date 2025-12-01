# US Stock RSI-Williams %R Notifier

[![Python](https://img.shields.io/badge/python-3.11+-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

미국 주식에 대해 RSI + Williams %R 지표를 기반으로 매수/매도 신호를 텔레그램으로 알려주는 봇

## Features

- **실시간 모니터링**: 30분 간격으로 70+ 종목 분석
- **동적 티커 관리**: 런타임에 종목 추가/삭제 가능
- **텔레그램 알림**: 매수/매도 신호 즉시 알림
- **백테스팅**: 전략 성과 검증 기능
- **Paper Trading**: 가상 거래 기록 및 통계 (PostgreSQL)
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
```bash
# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# Paper Trading (PostgreSQL via SSH tunnel)
SSH_HOST=your_server_ip
SSH_USER=your_ssh_user
SSH_KEY_PATH=~/.ssh/id_rsa
DB_HOST=localhost
DB_PORT=5432
DB_NAME=us_rsi_william_notifier_db
DB_USER=your_db_user
DB_PASSWORD=your_db_password
PAPER_TRADING_INITIAL_CASH=100000
```

### Telegram Bot Setup

1. 텔레그램에서 @BotFather 검색
2. `/newbot` 명령어로 새 봇 생성
3. 받은 토큰을 `.env` 파일에 설정

## Usage

### CLI Commands

```bash
# Start monitor + bot together (권장)
us-rsi-william-notifier start

# Or run separately
us-rsi-william-notifier monitor    # 자동 모니터링만
us-rsi-william-notifier bot        # 텔레그램 봇만

# Or run as module
python -m us_rsi_william_notifier start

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

# Paper Trading
us-rsi-william-notifier paper init              # DB 초기화
us-rsi-william-notifier paper status            # 포트폴리오 현황
us-rsi-william-notifier paper trades            # 거래 내역
us-rsi-william-notifier paper stats             # 통계
us-rsi-william-notifier paper buy AAPL 1000     # $1000 매수
us-rsi-william-notifier paper sell AAPL         # 전량 매도
us-rsi-william-notifier paper execute           # 시그널 자동 실행
us-rsi-william-notifier paper reset             # 데이터 초기화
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

**티커 관리**
- `/add TICKER` - 티커 추가 (예: `/add TSLA`)
- `/remove TICKER` - 티커 삭제
- `/list` - 모니터링 중인 티커 목록
- `/scan` - 즉시 스캔 실행
- `/reset` - 기본 티커로 초기화

**Paper Trading**
- `/status` - 포트폴리오 현황
- `/trades [N]` - 최근 거래 내역 (기본 10개)
- `/stats` - 거래 통계 (승률, 수익/손실)
- `/init` - Paper trading 초기화 (확인 필요)

- `/help` - 도움말

### Background Execution (nohup)

서버에서 백그라운드로 실행하려면 `nohup` 사용:

```bash
# logs 폴더 생성
mkdir -p logs

# Monitor + Bot 함께 실행 (권장)
nohup us-rsi-william-notifier start >> logs/app_$(date +%Y%m%d).log 2>&1 &

# 또는 따로 실행
nohup us-rsi-william-notifier monitor >> logs/monitor_$(date +%Y%m%d).log 2>&1 &
nohup us-rsi-william-notifier bot >> logs/bot_$(date +%Y%m%d).log 2>&1 &

# 프로세스 확인
ps aux | grep us-rsi-william-notifier

# 로그 확인
tail -f logs/app_$(date +%Y%m%d).log

# 프로세스 종료
pkill -f "us-rsi-william-notifier"

# 오래된 로그 정리 (30일 이상)
find logs -name "*.log" -mtime +30 -delete
```

**권장: screen 또는 tmux 사용**커밋 

```bash
# screen 사용
screen -S notifier
us-rsi-william-notifier start
# Ctrl+A, D로 detach

# 다시 접속
screen -r notifier

# tmux 사용
tmux new -s notifier
us-rsi-william-notifier start
# Ctrl+B, D로 detach

# 다시 접속
tmux attach -t notifier
```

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
├── src/us_rsi_william_notifier/
│   ├── __init__.py          # Public API
│   ├── core/                 # Config, logger, market
│   ├── analysis/             # Indicators, scanner, backtest
│   ├── notification/         # Telegram
│   ├── data/                 # Ticker management
│   ├── database/             # Paper trading (PostgreSQL)
│   └── cli/                  # CLI, monitor, bot
├── data/                     # Ticker data files
├── pyproject.toml            # Package config
└── .env.example              # Environment template
```

## License

MIT
