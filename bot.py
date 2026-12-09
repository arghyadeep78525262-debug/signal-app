import time
from datetime import datetime
import pandas as pd
import numpy as np
import requests
import yfinance as yf

# ==========================================
# TELEGRAM CONFIG (TOMAR DETAILS)
# ==========================================
TG_TOKEN = "9092789007:AAEstruE_WSEFZBp59tiHAwa2f5lgr-8My8"
TG_CHAT_ID = "1543178101"

# ==========================================
# SETTINGS
# ==========================================
SYMBOLS = [
    "BTC-USD", "ETH-USD", "SOL-USD",  # Crypto
    "^NSEI", "RELIANCE.NS",           # Indian
    "GC=F",                           # Gold
    "AAPL", "TSLA"                    # US
]
TIMEFRAME = "5m"
PERIOD = "5d"
CHECK_INTERVAL = 60 # Prottek 60 second e market check korbe

NAMES = {
    "^NSEI": "Nifty 50", "GC=F": "Gold", "BTC-USD": "Bitcoin", 
    "ETH-USD": "Ethereum", "SOL-USD": "Solana", "RELIANCE.NS": "Reliance",
    "AAPL": "Apple", "TSLA": "Tesla"
}

def send_telegram(text):
    try:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"
        payload = {"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}
        requests.post(url, data=payload, timeout=10)
    except Exception as e:
        print(f"Telegram Error: {e}")

def analyze_market(symbol):
    try:
        df = yf.download(symbol, interval=TIMEFRAME, period=PERIOD, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        
        if len(df) < 50:
            return None

        # Indicators
        df["EMA_9"] = df["Close"].ewm(span=9, adjust=False).mean()
        df["EMA_21"] = df["Close"].ewm(span=21, adjust=False).mean()
        df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
        
        delta = df["Close"].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        df["RSI"] = 100 - (100 / (1 + gain/loss))
        
        tr = pd.concat([df["High"]-df["Low"], (df["High"]-df["Close"].shift()).abs(), (df["Low"]-df["Close"].shift()).abs()], axis=1).max(axis=1)
        df["ATR"] = tr.ewm(alpha=1/14, adjust=False).mean()

        # FVG & Patterns
        df['Bull_FVG'] = 0
        df['Bear_FVG'] = 0
        df['Bull_Engulf'] = 0
        df['Bear_Engulf'] = 0
        
        for i in range(2, len(df)):
            if df['Low'].iloc[i] > df['High'].iloc[i-2]: df.loc[df.index[i], 'Bull_FVG'] = 1
            if df['High'].iloc[i] < df['Low'].iloc[i-2]: df.loc[df.index[i], 'Bear_FVG'] = 1
            if df['Close'].iloc[i] > df['Open'].iloc[i] and df['Close'].iloc[i-1] < df['Open'].iloc[i-1]:
                if df['Close'].iloc[i] > df['Open'].iloc[i-1] and df['Open'].iloc[i] < df['Close'].iloc[i-1]: df.loc[df.index[i], 'Bull_Engulf'] = 1
            if df['Close'].iloc[i] < df['Open'].iloc[i] and df['Close'].iloc[i-1] > df['Open'].iloc[i-1]:
                if df['Close'].iloc[i] < df['Open'].iloc[i-1] and df['Open'].iloc[i] > df['Close'].iloc[i-1]: df.loc[df.index[i], 'Bear_Engulf'] = 1

        last = df.iloc[-2] # Closed Candle
        score = 0.0
        
        if last["Close"] > last["EMA_50"]: score += 15
        else: score -= 15
        if last["EMA_9"] > last["EMA_21"]: score += 15
        else: score -= 15
        if last["Bull_FVG"] == 1: score += 25
        if last["Bear_FVG"] == 1: score -= 25
        if last["Bull_Engulf"] == 1: score += 15
        if last["Bear_Engulf"] == 1: score -= 15
        if last["RSI"] < 30: score += 15
        elif last["RSI"] > 70: score -= 15

        conf = abs(score)
        sig = "WAIT"
        if conf >= 75:
            sig = "BUY" if score > 0 else "SELL"

        price = last["Close"]
        atr = last["ATR"]
        sl, tp = None, None
        
        if sig == "BUY":
            sl = price - (1.5 * atr)
            tp = price + (3.0 * atr)
        elif sig == "SELL":
            sl = price + (1.5 * atr)
            tp = price - (3.0 * atr)

        return sig, conf, price, sl, tp
        
    except Exception as e:
        print(f"Error analyzing {symbol}: {e}")
        return None

# ==========================================
# MAIN LOOP (24/7 RUNS IN BACKGROUND)
# ==========================================
print("🚀 Background Bot Started! Monitoring market...")
last_signals = {}

while True:
    for symbol in SYMBOLS:
        result = analyze_market(symbol)
        
        if result:
            sig, conf, price, sl, tp = result
            
            # Send Alert only if signal changed and it's a valid Buy/Sell
            if sig in ["BUY", "SELL"]:
                if last_signals.get(symbol) != sig:
                    asset_name = NAMES.get(symbol, symbol)
                    msg = (
                        f"🚨 *{sig} SIGNAL ALERT!* 🚨\n\n"
                        f"💎 *Asset:* {asset_name} ({symbol})\n"
                        f"⏳ *Timeframe:* {TIMEFRAME}\n"
                        f"💰 *Entry Price:* {price:.4f}\n"
                        f"🛑 *Stop Loss:* {sl:.4f}\n"
                        f"🎯 *Target:* {tp:.4f}\n"
                        f"📊 *Confidence:* {conf}%"
                    )
                    send_telegram(msg)
                    last_signals[symbol] = sig
                    print(f"Alert Sent for {symbol}: {sig}")
            else:
                last_signals[symbol] = "WAIT"

    # Wait before next scan (60 seconds)
    time.sleep(CHECK_INTERVAL)