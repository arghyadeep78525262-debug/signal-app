import time
from datetime import datetime, timezone
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ================================================================
# PAGE CONFIG
# ================================================================
st.set_page_config(
    page_title="⚡ Signal Pro LIVE",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ================================================================
# CONSTANTS
# ================================================================
MARKETS = {
    "🪙 Crypto":      ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"],
    "🇮🇳 Indian":      ["^NSEI", "^NSEBANK", "RELIANCE.NS", "TCS.NS",
                        "HDFCBANK.NS", "INFY.NS", "SBIN.NS", "TATAMOTORS.NS"],
    "🥇 Gold/Silver": ["GC=F", "SI=F", "GOLDBEES.NS", "SILVERBEES.NS", "CL=F"],
    "🇺🇸 US":         ["AAPL", "MSFT", "TSLA", "NVDA", "^GSPC"],
    "💱 Forex":       ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "USDINR=X"],
}

NAMES = {
    "^NSEI": "Nifty 50", "^NSEBANK": "Bank Nifty",
    "GC=F": "Gold (Intl)", "SI=F": "Silver (Intl)",
    "GOLDBEES.NS": "Gold ETF", "SILVERBEES.NS": "Silver ETF",
    "CL=F": "Crude Oil", "^GSPC": "S&P 500",
    "USDINR=X": "USD/INR", "EURUSD=X": "EUR/USD",
    "GBPUSD=X": "GBP/USD", "USDJPY=X": "USD/JPY",
    "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum",
    "SOL-USD": "Solana", "BNB-USD": "BNB", "XRP-USD": "XRP",
    "RELIANCE.NS": "Reliance", "TCS.NS": "TCS",
    "HDFCBANK.NS": "HDFC Bank", "INFY.NS": "Infosys",
    "SBIN.NS": "SBI", "TATAMOTORS.NS": "Tata Motors",
}

name = lambda s: NAMES.get(s, s)
fmt  = lambda p: f"{p:,.4f}" if p < 10 else f"{p:,.2f}"

PERIODS = {"1m": "5d", "5m": "5d", "15m": "30d", "30m": "30d", "1h": "60d", "1d": "1y"}
HTF     = {"1m": "5m", "5m": "15m", "15m": "1h", "30m": "1h", "1h": "1d", "1d": None}

# ================================================================
# PREMIUM CSS UI (GLASSMORPHISM & NEON)
# ================================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');

/* Main Background */
.stApp {
    background: radial-gradient(circle at top left, #1a1c29, #0d0f17);
    color: #e2e8f0;
    font-family: 'Outfit', sans-serif;
}
.block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 1100px; }

/* Header */
.app-header {
    background: linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.01) 100%);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255,255,255,0.1);
    padding: 20px; border-radius: 20px; text-align: center; margin-bottom: 20px;
    box-shadow: 0 8px 32px 0 rgba(0,0,0,0.37);
}
.app-title { font-size: 2.2rem; font-weight: 800; letter-spacing: 2px; margin: 0; background: -webkit-linear-gradient(45deg, #00d2ff, #3a7bd5); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.app-sub { opacity: 0.7; font-size: 0.9rem; margin-top: 5px; letter-spacing: 1px; }

/* Custom Radio Buttons (Pills) */
div[role="radiogroup"] { gap: 10px !important; flex-wrap: wrap !important; justify-content: center; }
div[role="radiogroup"] > label {
    background: rgba(255,255,255,0.03) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: 30px !important;
    padding: 8px 16px !important;
    margin: 0 !important;
    cursor: pointer; transition: all 0.3s ease;
    font-weight: 600 !important; color: #a0aec0 !important;
}
div[role="radiogroup"] > label:hover {
    background: rgba(255,255,255,0.08) !important; transform: translateY(-2px);
}
div[role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(135deg, #3a7bd5, #00d2ff) !important;
    border-color: transparent !important; color: white !important;
    box-shadow: 0 0 15px rgba(0, 210, 255, 0.4);
}
div[role="radiogroup"] > label > div:first-child { display: none !important; } /* Hide circle */

/* Hero Signal Card */
.hero {
    border-radius: 24px; padding: 30px 20px; text-align: center; color: white;
    position: relative; overflow: hidden; margin-bottom: 20px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.5); border: 1px solid rgba(255,255,255,0.1);
    transition: all 0.4s ease;
}
.hero.buy  { background: linear-gradient(135deg, rgba(22, 199, 132, 0.15), rgba(22, 199, 132, 0.05)); border-color: rgba(22, 199, 132, 0.3); box-shadow: 0 0 40px rgba(22, 199, 132, 0.15); }
.hero.sell { background: linear-gradient(135deg, rgba(234, 57, 67, 0.15), rgba(234, 57, 67, 0.05)); border-color: rgba(234, 57, 67, 0.3); box-shadow: 0 0 40px rgba(234, 57, 67, 0.15); }
.hero.hold { background: linear-gradient(135deg, rgba(113, 128, 150, 0.15), rgba(113, 128, 150, 0.05)); border-color: rgba(113, 128, 150, 0.3); }

.hero .hdr-line { display: flex; justify-content: space-between; font-size: 0.9rem; margin-bottom: 10px; color: #cbd5e0; }
.hero .live-badge { background: rgba(0,0,0,0.4); padding: 4px 12px; border-radius: 20px; font-size: 0.75rem; font-weight: 700; display: flex; align-items: center; gap: 6px; letter-spacing: 1px; }
.hero .live-dot { width: 8px; height: 8px; border-radius: 50%; background: #ff4757; animation: pulse 1.5s infinite; }
@keyframes pulse { 0% { box-shadow: 0 0 0 0 rgba(255, 71, 87, 0.7); } 70% { box-shadow: 0 0 0 10px rgba(255, 71, 87, 0); } 100% { box-shadow: 0 0 0 0 rgba(255, 71, 87, 0); } }

.hero .sig-big { font-size: 4.5rem; font-weight: 800; letter-spacing: 8px; margin: 10px 0; text-shadow: 0 0 20px rgba(255,255,255,0.2); }
.hero.buy .sig-big { color: #16c784; }
.hero.sell .sig-big { color: #ea3943; }
.hero.hold .sig-big { color: #a0aec0; }
.hero .price-big { font-size: 2rem; font-weight: 600; color: #fff; }
.hero .delta { font-size: 1.1rem; font-weight: 400; opacity: 0.8; }

/* Stat Cards */
.stat-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 15px; margin: 20px 0; }
.stat-card {
    background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px; padding: 16px 12px; text-align: center;
    backdrop-filter: blur(5px); transition: all 0.3s ease;
}
.stat-card:hover { transform: translateY(-4px); background: rgba(255,255,255,0.06); box-shadow: 0 8px 20px rgba(0,0,0,0.2); }
.stat-card .lbl { font-size: 0.75rem; color: #a0aec0; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 8px; }
.stat-card .val { font-size: 1.3rem; font-weight: 700; color: #fff; }
.stat-card.green .val { color: #16c784; text-shadow: 0 0 10px rgba(22,199,132,0.3); }
.stat-card.red .val { color: #ea3943; text-shadow: 0 0 10px rgba(234,57,67,0.3); }
.stat-card.blue .val { color: #3a7bd5; }

/* Scanner Cards */
.scan-card {
    background: rgba(255,255,255,0.03); border-radius: 16px; padding: 18px;
    margin-bottom: 15px; border: 1px solid rgba(255,255,255,0.08);
    transition: all 0.3s ease; position: relative; overflow: hidden;
}
.scan-card:hover { transform: translateY(-3px); background: rgba(255,255,255,0.06); box-shadow: 0 10px 25px rgba(0,0,0,0.3); }
.scan-card.buy { border-left: 4px solid #16c784; }
.scan-card.sell { border-left: 4px solid #ea3943; }
.scan-card.hold { border-left: 4px solid #718096; }

.scan-card .sc-head { display: flex; justify-content: space-between; font-weight: 600; font-size: 1rem; color: #e2e8f0; }
.scan-card .sc-sig { font-size: 1.6rem; font-weight: 800; margin: 8px 0; letter-spacing: 1px; }
.scan-card.buy .sc-sig { color: #16c784; }
.scan-card.sell .sc-sig { color: #ea3943; }
.scan-card.hold .sc-sig { color: #a0aec0; }
.scan-card .sc-price { font-size: 0.9rem; color: #a0aec0; }
.scan-card .conf-bar { height: 4px; background: rgba(255,255,255,0.1); border-radius: 2px; margin-top: 12px; overflow: hidden; }
.scan-card .conf-bar > div { height: 100%; border-radius: 2px; background: linear-gradient(90deg, #3a7bd5, #00d2ff); }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 20px; justify-content: center; background: transparent; }
.stTabs [data-baseweb="tab"] { font-size: 1.1rem; font-weight: 600; color: #a0aec0; border-bottom: 2px solid transparent; padding: 10px 20px; }
.stTabs [aria-selected="true"] { color: #00d2ff !important; border-bottom: 2px solid #00d2ff !important; background: transparent !important; }

/* Countdown Timer */
.countdown { display: flex; align-items: center; justify-content: center; gap: 8px; font-family: monospace; font-size: 1rem; font-weight: 700; padding: 10px; background: rgba(255,255,255,0.05); border: 1px solid rgba(255,255,255,0.1); border-radius: 12px; color: #e2e8f0; }

/* Hide Default Elements */
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ================================================================
# INDICATORS & LOGIC
# ================================================================
def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def atr(df, n=14):
    pc = df["Close"].shift()
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-pc).abs(), (df["Low"]-pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1/n, adjust=False).mean()

def add_indicators(df, fast, slow):
    df = df.copy()
    df["EMA_F"] = df["Close"].ewm(span=fast, adjust=False).mean()
    df["EMA_S"] = df["Close"].ewm(span=slow, adjust=False).mean()
    df["RSI"]   = rsi(df["Close"])
    macd = df["Close"].ewm(span=12, adjust=False).mean() - df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD_H"] = macd - macd.ewm(span=9, adjust=False).mean()
    df["ATR"] = atr(df)
    df["BB_MID"] = df["Close"].rolling(20).mean()
    bb = df["Close"].rolling(20).std()
    df["BB_UP"] = df["BB_MID"] + 2*bb
    df["BB_DN"] = df["BB_MID"] - 2*bb
    df["VOL_MA"] = df["Volume"].rolling(20).mean()
    return df

def generate_signal(df, df_htf=None):
    if len(df) < 30:
        return "HOLD", 0, 0, 0, ["Enough candles nei"]
    
    last, prev = df.iloc[-2], df.iloc[-3]
    score, max_score, reasons = 0.0, 0.0, []
    
    max_score += 1.5
    if last.EMA_F > last.EMA_S:
        score += 1.5
        reasons.append("📈 EMA trend UP")
    else:
        score -= 1.5
        reasons.append("📉 EMA trend DOWN")
    
    max_score += 2.0
    if prev.EMA_F <= prev.EMA_S and last.EMA_F > last.EMA_S:
        score += 2.0
        reasons.append("✅ Bullish EMA crossover")
    elif prev.EMA_F >= prev.EMA_S and last.EMA_F < last.EMA_S:
        score -= 2.0
        reasons.append("❌ Bearish EMA crossover")
    
    max_score += 1.5
    if last.RSI < 30:
        score += 1.5
        reasons.append(f"🟢 RSI {last.RSI:.0f} oversold")
    elif last.RSI > 70:
        score -= 1.5
        reasons.append(f"🔴 RSI {last.RSI:.0f} overbought")
    elif last.RSI < 45:
        score += 0.5
        reasons.append(f"🟡 RSI {last.RSI:.0f} weak")
    elif last.RSI > 55:
        score -= 0.5
        reasons.append(f"🟡 RSI {last.RSI:.0f} strong")
    
    max_score += 1.5
    if last.MACD_H > 0 and last.MACD_H > prev.MACD_H:
        score += 1.5
        reasons.append("🚀 MACD rising")
    elif last.MACD_H < 0 and last.MACD_H < prev.MACD_H:
        score -= 1.5
        reasons.append("⚠️ MACD falling")
    
    max_score += 1.0
    if prev.VOL_MA > 0 and last.Volume > prev.VOL_MA * 1.5:
        if last.Close > last.Open:
            score += 1.0
            reasons.append("📊 High Vol Bullish")
        else:
            score -= 1.0
            reasons.append("📊 High Vol Bearish")

    if df_htf is not None and len(df_htf) > 50:
        max_score += 2.0
        h = df_htf.iloc[-1]
        if h["Close"] > h["EMA_S"]:
            score += 2.0
            reasons.append("🌊 Higher-TF UP")
        else:
            score -= 2.0
            reasons.append("🌊 Higher-TF DOWN")

    confidence = int(abs(score) / max_score * 100) if max_score > 0 else 0
    thr = 0.35 * max_score
    if score >= thr:
        sig = "BUY"
    elif score <= -thr:
        sig = "SELL"
    else:
        sig = "HOLD"
        
    return sig, round(score, 1), round(max_score, 1), confidence, reasons

def risk_levels(price, a, sig, rr=2.0, mult=1.5):
    if sig == "BUY":
        return price - mult*a, price + mult*rr*a
    if sig == "SELL":
        return price + mult*a, price - mult*rr*a
    return None, None

def seconds_to_next(interval_str):
    m = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "1d": 1440}[interval_str]
    now = datetime.now(timezone.utc)
    s = now.hour*3600 + now.minute*60 + now.second
    return (m*60) - (s % (m*60))

def fmt_cd(secs):
    return f"{secs//60}:{secs%60:02d}"

@st.cache_data(ttl=25, show_spinner=False)
def load(symbol, interval, period):
    try:
        df = yf.download(symbol, interval=interval, period=period, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        return df if not df.empty else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

def telegram(token, chat_id, text):
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage", data={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception:
        pass

# ================================================================
# HEADER UI
# ================================================================
st.markdown('<div class="app-header"><h1 class="app-title">⚡ SIGNAL PRO LIVE</h1><div class="app-sub">Premium 5-Minute Trade Signals</div></div>', unsafe_allow_html=True)

market = st.radio("Market", list(MARKETS.keys()), horizontal=True, label_visibility="collapsed")

c1, c2 = st.columns([4, 1])
with c1:
    interval = st.radio("Timeframe", ["1m", "5m", "15m", "30m", "1h", "1d"], index=1, horizontal=True, label_visibility="collapsed", key="tf")
with c2:
    st.markdown(f'<div class="countdown">⏱ {fmt_cd(seconds_to_next(interval))}</div>', unsafe_allow_html=True)
period = PERIODS[interval]

with st.expander("⚙️ Advanced Settings", expanded=False):
    sc1, sc2, sc3 = st.columns(3)
    fast    = sc1.number_input("Fast EMA", 5, 100, 20)
    slow    = sc2.number_input("Slow EMA", 10, 300, 50)
    refresh = sc3.number_input("Auto-refresh (sec, 0=off)", 0, 600, 30)
    sc4, sc5 = st.columns(2)
    capital  = sc4.number_input("Capital", 1000, 10_000_000, 100_000, step=1000)
    risk_pct = sc5.number_input("Risk per trade (%)", 0.25, 5.0, 1.0, step=0.25)
    sc6, sc7 = st.columns(2)
    tg_token = sc6.text_input("Telegram Token", type="password")
    tg_chat  = sc7.text_input("Telegram Chat ID")

tab_chart, tab_scan = st.tabs(["📊 LIVE CHART", "🔎 MARKET SCANNER"])

# ---------------- CHART TAB ----------------
with tab_chart:
    opt_col, cust_col = st.columns([2, 1])
    with opt_col:
        symbol = st.selectbox("Select Asset", MARKETS[market], format_func=name, key=f"sym_sel_{market}")
    with cust_col:
        custom = st.text_input("Custom Symbol", placeholder="e.g. TATASTEEL.NS", key="sym_cust")
        if custom.strip():
            symbol = custom.strip()

    with st.spinner("Fetching live data..."):
        df = load(symbol, interval, period)

    if df.empty or len(df) < max(slow, 30) + 2:
        st.error("❌ Data unavailable. Market closed or invalid symbol.")
        st.stop()

    df = add_indicators(df, fast, slow)
    
    df_htf = None
    if HTF[interval]:
        df_htf = load(symbol, HTF[interval], PERIODS[HTF[interval]])
        if not df_htf.empty:
            df_htf = add_indicators(df_htf, fast, slow)

    sig, score, max_score, conf, reasons = generate_signal(df, df_htf)
    
    live_price = df["Close"].iloc[-1]
    closed_price = df["Close"].iloc[-2]
    a = df["ATR"].iloc[-2]
    sl, tp = risk_levels(closed_price, a, sig)
    delta = (live_price - closed_price) / closed_price * 100

    # HERO CARD
    st.markdown(
        f'<div class="hero {sig.lower()}">'
        f'  <div class="hdr-line"><div>{name(symbol)} • {interval} • Conf <b>{conf}%</b></div>'
        f'  <div class="live-badge"><span class="live-dot"></span>LIVE</div></div>'
        f'  <div class="sig-big">{sig}</div>'
        f'  <div class="price-big">{fmt(live_price)} <span class="delta">({delta:+.2f}%)</span></div>'
        f'  <div style="font-size:0.8rem; opacity:0.6; margin-top:8px;">Score {score:+g}/{max_score:g} • Candle {df.index[-2].strftime("%d %b %H:%M")} UTC</div>'
        f'</div>', unsafe_allow_html=True)

    # STATS
    vol_ratio = (df["Volume"].iloc[-2] / df["VOL_MA"].iloc[-2]) if df["VOL_MA"].iloc[-2] > 0 else 0
    
    st.markdown(
        f'<div class="stat-row">'
        f'  <div class="stat-card red"><div class="lbl">Stop Loss</div><div class="val">{fmt(sl) if sl else "–"}</div></div>'
        f'  <div class="stat-card green"><div class="lbl">Target (1:2)</div><div class="val">{fmt(tp) if tp else "–"}</div></div>'
        f'  <div class="stat-card blue"><div class="lbl">Confidence</div><div class="val">{conf}%</div></div>'
        f'  <div class="stat-card"><div class="lbl">RSI</div><div class="val">{df["RSI"].iloc[-2]:.0f}</div></div>'
        f'</div>', unsafe_allow_html=True)

    if sl and sig != "HOLD":
        risk_amt = capital * risk_pct / 100
        per_unit = abs(closed_price - sl)
        if per_unit > 0:
            st.info(f"💰 **Trade Setup:** Buy ~{risk_amt / per_unit:,.2f} units | Risk: {fmt(risk_amt)} | SL: {fmt(sl)} | TP: {fmt(tp)}")

    with st.expander("🧠 Signal Reasoning", expanded=False):
        for r in reasons:
            st.markdown(f"• {r}")

    # CHART
    cdf = df.tail(150)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.6, 0.2, 0.2], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=cdf.index, open=cdf.Open, high=cdf.High, low=cdf.Low, close=cdf.Close, name="Price", increasing_line_color="#16c784", decreasing_line_color="#ea3943"), 1, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.EMA_F, name="Fast EMA", line=dict(width=1.5, color="#3a7bd5")), 1, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.EMA_S, name="Slow EMA", line=dict(width=1.5, color="#f5a524")), 1, 1)
    
    colors = ["#16c784" if c >= o else "#ea3943" for o, c in zip(cdf.Open, cdf.Close)]
    fig.add_trace(go.Bar(x=cdf.index, y=cdf.Volume, name="Vol", marker_color=colors, showlegend=False), 2, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.RSI, name="RSI", line=dict(color="#a78bfa")), 3, 1)
    
    fig.add_hline(y=70, line_dash="dot", line_color="#ea3943", row=3, col=1)
    fig.add_hline(y=30, line_dash="dot", line_color="#16c784", row=3, col=1)
    
    if sl and tp:
        fig.add_hline(y=sl, line_dash="dash", line_color="#ea3943", row=1, col=1, annotation_text=f"SL {fmt(sl)}", annotation_position="left")
        fig.add_hline(y=tp, line_dash="dash", line_color="#16c784", row=1, col=1, annotation_text=f"TP {fmt(tp)}", annotation_position="left")
    
    fig.update_layout(height=600, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h", y=1.02), template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

# ---------------- SCANNER TAB ----------------
with tab_scan:
    st.markdown(f"#### {market} — Live Scan ({interval})")
    syms = MARKETS[market]
    results = []
    
    with st.spinner(f"Scanning {len(syms)} symbols..."):
        for s in syms:
            d = load(s, interval, period)
            
            if d.empty or len(d) < max(slow, 30) + 2:
                results.append((s, None, None, None, None, 0))
                continue
                
            d = add_indicators(d, fast, slow)
            
            htf = None
            if HTF[interval]:
                htf = load(s, HTF[interval], PERIODS[HTF[interval]])
                if not htf.empty:
                    htf = add_indicators(htf, fast, slow)
                    
            sg, sc, ms, cf, _ = generate_signal(d, htf)
            live_p = d["Close"].iloc[-1]
            chg = (live_p - d["Close"].iloc[-2]) / d["Close"].iloc[-2] * 100
            results.append((s, sg, sc, cf, live_p, chg))

    order = {"BUY": 0, "SELL": 1, "HOLD": 2, None: 3}
    results.sort(key=lambda r: (order[r[1]], -(r[3] or 0)))
    cols = st.columns(2)
    
    for i, (s, sg, sc, cf, p, chg) in enumerate(results):
        with cols[i % 2]:
            if sg is None:
                st.markdown(f'<div class="scan-card hold"><div class="sc-head"><span>{name(s)}</span></div><div class="sc-sig">—</div><div class="sc-price">Market Closed</div></div>', unsafe_allow_html=True)
            else:
                st.markdown(
                    f'<div class="scan-card {sg.lower()}">'
                    f'  <div class="sc-head"><span>{name(s)}</span> <span style="font-size:0.8rem; background:rgba(255,255,255,0.1); padding:2px 8px; border-radius:10px;">{cf}%</span></div>'
                    f'  <div class="sc-sig">{sg}</div>'
                    f'  <div class="sc-price">{fmt(p)} ({chg:+.2f}%)</div>'
                    f'  <div class="conf-bar"><div style="width:{cf}%"></div></div>'
                    f'</div>', unsafe_allow_html=True)

st.warning("⚠️ Educational tool only — NOT financial advice. Risk only 1-2% per trade.")

if refresh > 0:
    time.sleep(refresh)
    st.rerun()