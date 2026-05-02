# 📉 Quotex OTC Trend Monitor

A real-time trend detection bot that monitors all OTC assets on [Quotex](https://quotex.io/) and sends **bullish/bearish alerts** to Telegram the moment a sustained trend is detected.

---

## Features

- **Real-time price streaming** — subscribes to 1-minute candle streams for every OTC asset simultaneously
- **Trend detection** — flags an asset as bullish or bearish when all candles in a configurable lookback window close in the same direction
- **Telegram alerts** — sends formatted notifications with price, change %, and trend direction
- **Spam prevention** — per-asset cooldown prevents duplicate alerts within a configurable window
- **Partial candle protection** — ignores the first incomplete minute at startup so trend data is always clean

---

## Prerequisites

- Python 3.9+
- A Quotex account (email + password)
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- Your Telegram Chat ID

---

## Installation

```bash
git clone <your-repo-url>
cd <repo-directory>
pip install pyquotex python-telegram-bot
```

---

## Configuration

Open the script and fill in the following at the top of the file:

```python
# Quotex credentials
client = Quotex(
    email="your@email.com",
    password="your-password",
    lang="en",
)

# Telegram
TELEGRAM_TOKEN = "your-telegram-bot-token"
CHAT_ID        = "your-chat-id"
```

### Tunable Parameters

| Constant               | Default | Description                                                  |
|------------------------|---------|--------------------------------------------------------------|
| `LOOKBACK_MINUTES`     | `3`     | Consecutive minutes required to confirm a trend              |
| `CHECK_INTERVAL`       | `10`    | Seconds between price polls                                  |
| `NOTIFICATION_COOLDOWN`| `60`    | Seconds before the same asset can trigger another alert      |

---

## Usage

```bash
python monitor.py
```

The bot will connect to Quotex, discover all available OTC assets, and begin monitoring them concurrently. Alerts are sent to Telegram as trends are detected.

---

## How It Works

1. **Connect** — establishes a WebSocket connection to Quotex.
2. **Discover assets** — fetches all assets whose IDs end in `_otc`.
3. **Stream candles** — starts a 1-minute candle stream for each asset in parallel.
4. **Build minute bars** — tracks open/close prices per minute, discarding the partial first candle.
5. **Detect trend** — at the turn of each new minute, checks the last `LOOKBACK_MINUTES` candles. If all closed up → bullish; all closed down → bearish.
6. **Alert** — if a new trend is detected and the cooldown has elapsed, sends a Telegram message.

---

## Telegram Alert Format

```
🚀 BULLISH TREND DETECTED

Asset: EUR/USD_otc
Time: 2025-05-02 14:32:00
Trend: BULLISH for last 3 minutes

Price Change:
1.08423 → 1.08491
Change: +0.00068 (+0.063%)
```

---

## Notes

- All assets are monitored concurrently using `asyncio.gather` — adding more assets does not meaningfully increase CPU usage.
- The bot uses the **API timestamp** from Quotex (not the local system clock) to align candles correctly across time zones.
- Trend direction resets to neutral between signals, so a new alert fires if the trend flips and then re-establishes.
- Press `Ctrl+C` to stop — the connection is closed cleanly on exit.
