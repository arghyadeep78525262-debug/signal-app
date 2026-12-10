import time
from datetime import datetime, timezone
import pandas as pd
import numpy as np
import requests
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ================================================================
# PAGE CONFIG
# ================================================================
st.set_page_config(page_title="Signal Pro", page_icon="⚡", layout="centered", initial_sidebar_state="collapsed")

# TELEGRAM CONFIG
TG_TOKEN = "9092789007:AAEstruE_WSEFZBp59tiHAwa2f5lgr-8My8"
TG_CHAT_ID = "1543178101"

# ================================================================
# CONSTANTS
# ================================================================
MARKETS = {
    "Crypto": ["BTC-USD", "ETH-USD", "SOL-USD"],
    "Indian": ["^NSEI", "^NSEBANK", "RELIANCE.NS"],
    "Gold/Oil": ["GC=F", "SI=F", "CL=F"],
    "US": ["AAPL", "TSLA", "NVDA"],
    "Forex": ["EURUSD=X", "USDJPY=X", "USDINR=X"],
}
NAMES = {
    "^NSEI": "Nifty 50", "^NSEBANK": "Bank Nifty", "GC=F": "Gold", "SI=F": "Silver",
    "^GSPC": "S&P 500", "USDINR=X": "USD/INR", "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD",
    "USDJPY=X": "USD/JPY", "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "SOL-USD": "Solana",
    "RELIANCE.NS": "Reliance", "AAPL": "Apple", "TSLA": "Tesla", "NVDA": "Nvidia", "CL=F": "Crude Oil"
}
name = lambda s: NAMES.get(s, s)
fmt  = lambda p: f"{p:,.4f}" if p < 10 else f"{p:,.2f}"

PERIODS = {"1m": "5d", "5m": "5d", "15m": "30d", "30m": "30d", "1h": "60d"}
HTF     = {"1m": "5m", "5m": "15m", "15m": "1h", "30m": "1h", "1h": "1d"}

# ================================================================
# PROFESSIONAL NEON UI
# ================================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;500;700;900&display=swap');
.stApp { background-color: #0A0A0A; color: #E0E0E0; font-family: 'Inter', sans-serif; }
.block-container { padding-top: 1rem; padding-bottom: 2rem; max-width: 700px; }
#MainMenu, footer, header { visibility: hidden; }

.app-header { text-align: center; margin-bottom: 15px; }
.app-header h1 { font-size: 1.8rem; font-weight: 900; margin: 0; background: -webkit-linear-gradient(45deg, #00F0FF, #0055FF); -webkit-background-clip: text; -webkit-text-fill-color: transparent; letter-spacing: 2px; }
.app-header p { font-size: 0.8rem; color: #666; text-transform: uppercase; letter-spacing: 3px; }

div[data-baseweb="select"] > div { background-color: #1A1A1A; border: 1px solid #333; border-radius: 12px; color: white; }
div[role="radiogroup"] { gap: 8px !important; flex-wrap: wrap !important; justify-content: center; }
div[role="radiogroup"] > label { background: #1A1A1A !important; border: 1px solid #333 !important; border-radius: 10px !important; padding: 6px 12px !important; margin: 0 !important; font-size: 0.8rem; font-weight: 600 !important; color: #888 !important; transition: all 0.2s; }
div[role="radiogroup"] > label:has(input:checked) { background: #00F0FF !important; border-color: #00F0FF !important; color: #000 !important; box-shadow: 0 0 15px rgba(0, 240, 255, 0.4); }
div[role="radiogroup"] > label > div:first-child { display: none !important; }

.signal-card { border-radius: 20px; padding: 30px 20px; text-align: center; margin: 10px 0; position: relative; border: 1px solid #333; background: #121212; transition: all 0.3s ease; }
.signal-card.buy { border-color: #00FF88; background: rgba(0, 255, 136, 0.05); box-shadow: 0 0 40px rgba(0, 255, 136, 0.15); }
.signal-card.sell { border-color: #FF0055; background: rgba(255, 0, 85, 0.05); box-shadow: 0 0 40px rgba(255, 0, 85, 0.15); }
.signal-card.wait { border-color: #FFAA00; background: rgba(255, 170, 0, 0.05); box-shadow: 0 0 40px rgba(255, 170, 0, 0.05); }

.signal-card .asset { font-size: 1rem; color: #AAA; font-weight: 500; letter-spacing: 1px; margin-bottom: 10px; }
.signal-card .main-text { font-size: 5rem; font-weight: 900; line-height: 1; margin-bottom: 10px; letter-spacing: 4px; }
.signal-card.buy .main-text { color: #00FF88; text-shadow: 0 0 30px rgba(0, 255, 136, 0.5); }
.signal-card.sell .main-text { color: #FF0055; text-shadow: 0 0 30px rgba(255, 0, 85, 0.5); }
.signal-card.wait .main-text { color: #FFAA00; text-shadow: 0 0 30px rgba(255, 170, 0, 0.5); font-size: 3.5rem; }

.signal-card .price { font-size: 1.8rem; font-weight: 700; color: #FFF; }
.signal-card .price span { font-size: 1rem; color: #888; font-weight: 400; }

.grid-box { background: #121212; border: 1px solid #333; border-radius: 16px; padding: 20px; text-align: center; margin-bottom: 10px; }
.grid-box .lbl { font-size: 0.75rem; color: #666; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; }
.grid-box .val { font-size: 1.4rem; font-weight: 700; color: #FFF; }
.grid-box.sl { border-color: rgba(255, 0, 85, 0.3); }
.grid-box.sl .val { color: #FF0055; text-shadow: 0 0 10px rgba(255,0,85,0.3); }
.grid-box.tp { border-color: rgba(0, 255, 136, 0.3); }
.grid-box.tp .val { color: #00FF88; text-shadow: 0 0 10px rgba(0,255,136,0.3); }

.live-pill { display: inline-flex; align-items: center; gap: 6px; background: #1A1A1A; padding: 6px 14px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; color: #FFF; border: 1px solid #333; margin-bottom: 15px; }
.live-dot { width: 8px; height: 8px; background: #00FF88; border-radius: 50%; animation: pulse 1.5s infinite; }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0.7); } 70% { box-shadow: 0 0 0 8px rgba(0, 255, 136, 0); } 100% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0); } }
</style>
""", unsafe_allow_html=True)

# ================================================================
# BACKEND CALCULATIONS
# ================================================================
def calculate_indicators(df):
    df = df.copy()
    df["EMA_9"] = df["Close"].ewm(span=9, adjust=False).mean()
    df["EMA_21"] = df["Close"].ewm(span=21, adjust=False).mean()
    df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
    
    delta = df["Close"].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df["RSI"] = 100 - (100 / (1 + gain/loss))
    
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-df["Close"].shift()).abs(), (df["Low"]-df["Close"].shift()).abs()], axis=1).max(axis=1)
    df["ATR"] = tr.ewm(alpha=1/14, adjust=False).mean()
    return df

def detect_fvg_and_patterns(df):
    df = df.copy()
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
    return df

def generate_advanced_signal(df, df_htf=None):
    if len(df) < 50: return "WAIT", 0, None, None
    last = df.iloc[-2]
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
    if df_htf is not None and len(df_htf) > 50:
        htf_last = df_htf.iloc[-1]
        if htf_last["Close"] > htf_last["EMA_21"]: score += 15
        else: score -= 15
    confidence = abs(score)
    if confidence >= 75: sig = "BUY" if score > 0 else "SELL"
    else: sig = "WAIT"
    price = last["Close"]
    atr = last["ATR"]
    sl, tp = None, None
    if sig == "BUY":
        sl = price - (1.5 * atr)
        tp = price + (3.0 * atr)
    elif sig == "SELL":
        sl = price + (1.5 * atr)
        tp = price - (3.0 * atr)
    return sig, confidence, sl, tp

@st.cache_data(ttl=10, show_spinner=False) 
def load(symbol, interval, period):
    try:
        df = yf.download(symbol, interval=interval, period=period, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        if df.empty: return pd.DataFrame()
        df = calculate_indicators(df)
        df = detect_fvg_and_patterns(df)
        return df
    except Exception: return pd.DataFrame()

def send_telegram(text):
    try: requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data={"chat_id": TG_CHAT_ID, "text": text, "parse_mode": "Markdown"}, timeout=5)
    except Exception: pass

# ================================================================
# UI LAYOUT
# ================================================================
st.markdown('<div class="app-header"><h1>SIGNAL PRO</h1><p>Smart Money Algorithm</p></div>', unsafe_allow_html=True)

market = st.selectbox("Market", list(MARKETS.keys()), label_visibility="collapsed")
interval = st.radio("TF", ["1m", "5m", "15m", "30m", "1h"], index=1, horizontal=True, label_visibility="collapsed")
period = PERIODS[interval]
symbol = st.selectbox("Asset", MARKETS[market], format_func=name)

# CREATE TABS
tab_signal, tab_chart = st.tabs(["⚡ Live Signal", "📊 Custom Chart"])

# --- TAB 1: SIGNAL LOGIC ---
with tab_signal:
    with st.spinner(""):
        df = load(symbol, interval, period)
        df_htf = load(symbol, HTF[interval], PERIODS[HTF[interval]]) if HTF[interval] else None

    if df.empty or len(df) < 50:
        st.error("Data missing. Market might be closed.")
    else:
        sig, conf, sl, tp = generate_advanced_signal(df, df_htf)
        live_price = df["Close"].iloc[-1]
        prev_price = df["Close"].iloc[-2]
        delta = ((live_price - prev_price) / prev_price) * 100

        cls = "buy" if sig == "BUY" else "sell" if sig == "SELL" else "wait"
        
        st.markdown(
            f'<div class="signal-card {cls}">'
            f'  <div class="live-pill"><div class="live-dot"></div> LIVE</div>'
            f'  <div class="asset">{name(symbol)} • {interval}</div>'
            f'  <div class="main-text">{sig}</div>'
            f'  <div class="price">{fmt(live_price)} <span>({delta:+.2f}%)</span></div>'
            f'</div>', unsafe_allow_html=True
        )

        if sig in ["BUY", "SELL"]:
            c1, c2 = st.columns(2)
            with c1: st.markdown(f'<div class="grid-box sl"><div class="lbl">Stop Loss</div><div class="val">{fmt(sl)}</div></div>', unsafe_allow_html=True)
            with c2: st.markdown(f'<div class="grid-box tp"><div class="lbl">Target (1:2)</div><div class="val">{fmt(tp)}</div></div>', unsafe_allow_html=True)
            st.markdown(f'<div style="text-align:center; font-size:0.8rem; color:#888; margin-top:10px;">Algorithm Confidence: {conf}%</div>', unsafe_allow_html=True)

            key = f"alert_{symbol}_{interval}"
            if st.session_state.get(key) != sig:
                msg = f"🚨 *{sig} SIGNAL ALERT!* 🚨\n\n💎 *Asset:* {name(symbol)}\n⏳ *Timeframe:* {interval}\n💰 *Entry:* {fmt(live_price)}\n\n🛑 *Stop Loss:* {fmt(sl)}\n🎯 *Target:* {fmt(tp)}\n📊 *Confidence:* {conf}%"
                send_telegram(msg)
                st.session_state[key] = sig
        else:
            st.markdown('<div style="text-align:center; font-size:0.9rem; color:#FFAA00; margin-top:15px; font-weight:500;">Market is choppy. No setup right now.</div>', unsafe_allow_html=True)
            st.session_state[f"alert_{symbol}_{interval}"] = "WAIT"
            
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔄 Refresh Signal", use_container_width=True):
        st.rerun()

# --- TAB 2: CUSTOM CHART (PLOTLY) ---
with tab_chart:
    if not df.empty and len(df) > 50:
        cdf = df.tail(100) # Last 100 candles
        
        # Create Chart with Pan mode default
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.05)
        
        # Candlesticks
        fig.add_trace(go.Candlestick(
            x=cdf.index, open=cdf.Open, high=cdf.High, low=cdf.Low, close=cdf.Close,
            increasing_line_color="#00FF88", decreasing_line_color="#FF0055", name="Price"
        ), row=1, col=1)
        
        # EMAs
        fig.add_trace(go.Scatter(x=cdf.index, y=cdf.EMA_9, line=dict(color="#00F0FF", width=1.5), name="EMA 9"), row=1, col=1)
        fig.add_trace(go.Scatter(x=cdf.index, y=cdf.EMA_21, line=dict(color="#FFAA00", width=1.5), name="EMA 21"), row=1, col=1)
        
        # RSI
        fig.add_trace(go.Scatter(x=cdf.index, y=cdf.RSI, line=dict(color="#B600FF", width=1.5), name="RSI"), row=2, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color="#FF0055", row=2, col=1)
        fig.add_hline(y=30, line_dash="dot", line_color="#00FF88", row=2, col=1)

        # Update layout for smooth mobile interaction
        fig.update_layout(
            height=500, 
            template="plotly_dark", 
            xaxis_rangeslider_visible=False,
            margin=dict(l=0, r=0, t=10, b=0), 
            paper_bgcolor="rgba(0,0,0,0)", 
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=1.02, x=0),
            dragmode="pan",             # IMPORTANT: Fixes the auto-zoom on click
            yaxis=dict(fixedrange=True), # Stops Y-axis from zooming randomly
            xaxis=dict(fixedrange=False) # Allows panning left/right
        )
        
        # Plotly Config: Removes Toolbar and stops scroll zoom conflict
        chart_config = {
            'displayModeBar': False, 
            'scrollZoom': False,      # Prevents auto-zoom on scroll
            'doubleClick': 'reset',   # Double tap resets instead of zooming
            'displaylogo': False
        }
        
        st.plotly_chart(fig, use_container_width=True, config=chart_config)
    else:
        st.warning("Chart data not available.")