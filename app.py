"""
Multi-Market Trade Signal App (Crypto, Indian Stocks, US Stocks, Forex, Commodities)
Run:  streamlit run app.py
Educational tool only. NOT financial advice.
"""
import time
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(page_title="Trade Signal App", layout="wide")

# ---------- Market presets (Yahoo Finance symbols) ----------
MARKETS = {
    "Crypto": ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"],
    "Indian Stocks": ["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "^NSEI", "^NSEBANK"],
    "US Stocks": ["AAPL", "MSFT", "TSLA", "NVDA", "^GSPC"],
    "Forex": ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "USDINR=X"],
    "Commodities": ["GC=F", "SI=F", "CL=F"],
}

# ---------- Indicators ----------
def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def atr(df, n=14):
    pc = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()

def add_indicators(df, fast, slow):
    df = df.copy()
    df["EMA_F"] = df["Close"].ewm(span=fast, adjust=False).mean()
    df["EMA_S"] = df["Close"].ewm(span=slow, adjust=False).mean()
    df["RSI"] = rsi(df["Close"])
    macd = df["Close"].ewm(span=12, adjust=False).mean() - df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD_H"] = macd - macd.ewm(span=9, adjust=False).mean()
    df["ATR"] = atr(df)
    return df

# ---------- Signal logic ----------
def generate_signal(df):
    """Score-based: trend + RSI + MACD must agree. Returns (signal, score, reasons)."""
    last, prev = df.iloc[-1], df.iloc[-2]
    score, reasons = 0, []

    if last.EMA_F > last.EMA_S:
        score += 1; reasons.append("Trend UP (fast EMA > slow EMA)")
    else:
        score -= 1; reasons.append("Trend DOWN (fast EMA < slow EMA)")

    if prev.EMA_F <= prev.EMA_S and last.EMA_F > last.EMA_S:
        score += 1; reasons.append("Fresh bullish EMA crossover")
    elif prev.EMA_F >= prev.EMA_S and last.EMA_F < last.EMA_S:
        score -= 1; reasons.append("Fresh bearish EMA crossover")

    if last.RSI < 30:
        score += 1; reasons.append(f"RSI {last.RSI:.0f} oversold")
    elif last.RSI > 70:
        score -= 1; reasons.append(f"RSI {last.RSI:.0f} overbought")
    else:
        reasons.append(f"RSI {last.RSI:.0f} neutral")

    if last.MACD_H > 0 and last.MACD_H > prev.MACD_H:
        score += 1; reasons.append("MACD momentum rising")
    elif last.MACD_H < 0 and last.MACD_H < prev.MACD_H:
        score -= 1; reasons.append("MACD momentum falling")

    signal = "BUY" if score >= 2 else "SELL" if score <= -2 else "HOLD"
    return signal, score, reasons

def risk_levels(price, atr_val, signal, rr=2.0, mult=1.5):
    if signal == "BUY":
        sl = price - mult * atr_val; tp = price + mult * rr * atr_val
    elif signal == "SELL":
        sl = price + mult * atr_val; tp = price - mult * rr * atr_val
    else:
        return None, None
    return sl, tp

# ---------- Data ----------
@st.cache_data(ttl=20)
def load(symbol, interval, period):
    df = yf.download(symbol, interval=interval, period=period, progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna()

def telegram(token, chat_id, text):
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception as e:
        st.sidebar.warning(f"Telegram error: {e}")

# ---------- Sidebar ----------
st.sidebar.title("Settings")
market = st.sidebar.selectbox("Market", list(MARKETS))
symbol = st.sidebar.selectbox("Symbol", MARKETS[market])
custom = st.sidebar.text_input("Ba nijer symbol dao (Yahoo format)", "")
symbol = custom.strip() or symbol
interval = st.sidebar.selectbox("Timeframe", ["1m", "5m", "15m", "30m", "1h", "1d"], index=2)
period = {"1m": "5d", "5m": "5d", "15m": "30d", "30m": "30d", "1h": "60d", "1d": "1y"}[interval]
fast = st.sidebar.number_input("Fast EMA", 5, 100, 20)
slow = st.sidebar.number_input("Slow EMA", 10, 300, 50)
refresh = st.sidebar.number_input("Auto-refresh (sec, 0 = off)", 0, 600, 30)

st.sidebar.markdown("---")
st.sidebar.caption("Optional: Telegram alert (signal change hole message jabe)")
tg_token = st.sidebar.text_input("Bot token", type="password")
tg_chat = st.sidebar.text_input("Chat ID")

# ---------- Main ----------
st.title(f"Signal: {symbol}")
df = load(symbol, interval, period)

if df.empty or len(df) < max(slow, 30) + 2:
    st.error("Data pawa jay ni ba onek kom. Symbol/timeframe check koro.")
    st.stop()

df = add_indicators(df, fast, slow)
signal, score, reasons = generate_signal(df)
price, atr_val = df["Close"].iloc[-1], df["ATR"].iloc[-1]
sl, tp = risk_levels(price, atr_val, signal)

color = {"BUY": "green", "SELL": "red", "HOLD": "gray"}[signal]
c1, c2, c3, c4 = st.columns(4)
c1.markdown(f"### :{color}[{signal}]")
c2.metric("Price", f"{price:,.4f}")
c3.metric("Stop-loss", f"{sl:,.4f}" if sl else "-")
c4.metric("Target (1:2)", f"{tp:,.4f}" if tp else "-")
st.caption(f"Score: {score} (BUY >= +2, SELL <= -2)  |  Last candle: {df.index[-1]}")
with st.expander("Keno ei signal?", expanded=True):
    for r in reasons:
        st.write("•", r)

# Telegram alert on change
key = f"last_{symbol}_{interval}"
if signal != "HOLD" and st.session_state.get(key) != signal and tg_token and tg_chat:
    telegram(tg_token, tg_chat, f"{signal} {symbol} @ {price:.4f}\nSL {sl:.4f} | TP {tp:.4f}")
st.session_state[key] = signal

# Chart
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
fig.add_trace(go.Candlestick(x=df.index, open=df.Open, high=df.High, low=df.Low, close=df.Close, name="Price"), 1, 1)
fig.add_trace(go.Scatter(x=df.index, y=df.EMA_F, name=f"EMA {fast}"), 1, 1)
fig.add_trace(go.Scatter(x=df.index, y=df.EMA_S, name=f"EMA {slow}"), 1, 1)
fig.add_trace(go.Scatter(x=df.index, y=df.RSI, name="RSI"), 2, 1)
fig.add_hline(y=70, line_dash="dot", row=2, col=1)
fig.add_hline(y=30, line_dash="dot", row=2, col=1)
fig.update_layout(height=650, xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig, use_container_width=True)

st.warning("Eta shudhu educational tool. Financial advice noy. Real money te use korar age backtest koro, "
           "stop-loss maniye cholo, ar ek trade e capital er 1-2% er beshi risk nio na.")

if refresh > 0:
    time.sleep(refresh)
    st.rerun()
