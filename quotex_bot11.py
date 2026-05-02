from pyquotex.stable_api import Quotex
from pyquotex.utils.processor import get_color
from datetime import datetime
import asyncio
import time
from collections import defaultdict
from telegram import Bot

# Quotex Configuration
client = Quotex(
    email="mosesriku@gmail.com",
    password="qH#T9Q#v!5C8,ts",
    lang="en",
)

# Telegram Configuration
TELEGRAM_TOKEN = "8366276214:AAEb21DZAOLsztzQgrFodrO99pE59SRSNAw"
CHAT_ID = "5737643535"

# Trend Configuration
LOOKBACK_CANDLES = 3  # Check last N candles for trend
CHECK_INTERVAL = 60  # Check every 60 seconds
CANDLE_PERIOD = 60  # 1-minute candles
OFFSET = 60  # Get last 60 minutes of data

# Track last notification to avoid spam
last_notification = defaultdict(lambda: None)
NOTIFICATION_COOLDOWN = 30  # 5 minutes cooldown


async def send_telegram_alert(asset_display_name, trend, candles_data):
    """Send simple trend alert via Telegram"""
    try:
        bot = Bot(token=TELEGRAM_TOKEN)
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Calculate price change
        first_candle = candles_data[0]
        last_candle = candles_data[-1]
        first_price = first_candle['open']
        last_price = last_candle['close']
        change = last_price - first_price
        change_pct = (change / first_price) * 100 if first_price != 0 else 0
        
        if trend == "bullish":
            emoji = "🚀"
            trend_label = "BULLISH (GREEN)"
        else:
            emoji = "📉"
            trend_label = "BEARISH (RED)"
        
        # Format candle times
        first_time = datetime.fromtimestamp(first_candle['time']).strftime('%H:%M')
        last_time = datetime.fromtimestamp(last_candle['time']).strftime('%H:%M')
        
        message = f"""{emoji} {trend_label} TREND DETECTED

Asset: {asset_display_name}
Alert Time: {current_time}

Trend: {len(candles_data)} consecutive {trend_label.split()[1]} candles
Period: {first_time} - {last_time}

Price Movement:
{first_price:.5f} → {last_price:.5f}
Change: {change:+.5f} ({change_pct:+.3f}%)
"""
        
        await bot.send_message(chat_id=CHAT_ID, text=message)
        print(f"✅ Alert sent: {asset_display_name} - {trend_label}")
        
    except Exception as e:
        print(f"❌ Failed to send alert: {e}")


def check_trend(candles, n=7):
    """Check if last N candles are all the same color"""
    if len(candles) < n:
        return "neutral"
    
    last_n = candles[-n:]
    colors = [get_color(candle) for candle in last_n]
    
    # Check if all candles are green
    if all(color == "green" for color in colors):
        return "bullish"
    # Check if all candles are red
    elif all(color == "red" for color in colors):
        return "bearish"
    else:
        return "neutral"


async def monitor_asset(asset_id, asset_display_name, last_checked_time):
    """Monitor single asset and send alerts on trend detection"""
    try:
        start_time = time.time()
        
        # Get recent candles
        candles = await client.get_candles(asset_id, start_time, OFFSET, CANDLE_PERIOD)
        
        if not candles or len(candles) < LOOKBACK_CANDLES:
            return last_checked_time
        
        # Sort by time to ensure correct order
        candles = sorted(candles, key=lambda x: x['time'])
        
        # Get the latest candle time
        latest_candle_time = candles[-1]['time']
        
        # Only check if we have a new candle
        if latest_candle_time <= last_checked_time.get(asset_id, 0):
            return last_checked_time
        
        # Update last checked time
        last_checked_time[asset_id] = latest_candle_time
        
        # Check for trend
        trend = check_trend(candles, LOOKBACK_CANDLES)
        
        if trend != "neutral":
            # Check cooldown
            now = datetime.now()
            last_notif = last_notification[asset_id]
            
            if last_notif is None or (now - last_notif).total_seconds() >= NOTIFICATION_COOLDOWN:
                # Send alert
                await send_telegram_alert(
                    asset_display_name, 
                    trend, 
                    candles[-LOOKBACK_CANDLES:]
                )
                last_notification[asset_id] = now
                
                # Print to console
                candle_time = datetime.fromtimestamp(latest_candle_time).strftime('%H:%M:%S')
                print(f"🎯 {asset_display_name} @ {candle_time}: {trend.upper()} trend detected!")
        
        return last_checked_time
        
    except Exception as e:
        print(f"❌ Error monitoring {asset_display_name}: {e}")
        return last_checked_time


async def run_monitoring():
    """Main function to monitor all OTC assets"""
    
    print("="*60)
    print("🚀 CANDLE COLOR TREND MONITORING")
    print("="*60)
    
    check_connect, message = await client.connect()
    if not check_connect:
        print(f"❌ Connection error: {message}")
        return
    
    print("✅ Connected to Quotex!")
    
    # Get all OTC assets with display names
    all_assets = client.get_all_asset_name()
    otc_assets = [(asset[0], asset[1]) for asset in all_assets if asset[0].endswith('_otc')]
    
    print(f"\n📊 Found {len(otc_assets)} OTC assets")
    print(f"\n⚙️  Configuration:")
    print(f"   - Looking for: {LOOKBACK_CANDLES} consecutive same-color candles")
    print(f"   - Check interval: {CHECK_INTERVAL} seconds")
    print(f"   - Notification cooldown: {NOTIFICATION_COOLDOWN} seconds")
    print(f"   - Chat ID: {CHAT_ID}")
    
    print(f"\n{'='*60}")
    print(f"🎯 Starting monitoring...")
    print(f"{'='*60}\n")
    
    last_checked_time = {}
    
    try:
        while True:
            loop_start = time.time()
            
            # Check all assets
            for asset_id, display_name in otc_assets:
                last_checked_time = await monitor_asset(asset_id, display_name, last_checked_time)
                await asyncio.sleep(0.1)  # Small delay between assets
            
            # Wait for next check interval
            elapsed = time.time() - loop_start
            sleep_time = max(0, CHECK_INTERVAL - elapsed)
            
            if sleep_time > 0:
                print(f"⏳ Checked {len(otc_assets)} assets in {elapsed:.1f}s. Waiting {sleep_time:.1f}s...")
                await asyncio.sleep(sleep_time)
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Stopped by user")
    finally:
        await client.close()
        print("\n✅ Connection closed")


async def main():
    """Main entry point with auto-restart"""
    restart_count = 0
    max_restarts = 999  # Essentially unlimited
    
    while restart_count < max_restarts:
        try:
            print(f"\n{'='*60}")
            print(f"🚀 Starting monitoring (Run #{restart_count + 1})")
            print(f"{'='*60}\n")
            
            await run_monitoring()
            
            # If we exit normally, break
            print("Exited normally")
            break
            
        except KeyboardInterrupt:
            print("\n⚠️  Stopped by user")
            break
            
        except Exception as e:
            restart_count += 1
            print(f"\n❌ Error occurred: {e}")
            print(f"🔄 Auto-restarting in 10 seconds... (Restart #{restart_count})")
            
            # Send alert via Telegram
            try:
                await telegram_bot.send_message(
                    chat_id=CHAT_ID, 
                    text=f"⚠️ Bot crashed and restarted\n\nError: {str(e)}\nRestart #{restart_count}"
                )
            except:
                pass
            
            await asyncio.sleep(10)  # Wait before restarting


if __name__ == "__main__":
    asyncio.run(main())