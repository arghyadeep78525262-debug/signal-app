"""
Signal Pro - Multi-Market Trade Signal App (v2)
Crypto, Indian Stocks, Gold/Silver, US Stocks, Forex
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

st.set_page_config(page_title="Signal Pro", page_icon="📈", layout="wide",
                   initial_sidebar_state="collapsed")

# ---------------- Markets ----------------
MARKETS = {
    "🪙 Crypto": ["BTC-USD", "ETH-USD", "SOL-USD", "BNB-USD", "XRP-USD"],
    "🇮🇳 Indian": ["^NSEI", "^NSEBANK", "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", "SBIN.NS", "TATAMOTORS.NS"],
    "🥇 Gold/Silver": ["GC=F", "SI=F", "GOLDBEES.NS", "SILVERBEES.NS", "CL=F"],
    "🇺🇸 US": ["AAPL", "MSFT", "TSLA", "NVDA", "^GSPC"],
    "💱 Forex": ["EURUSD=X", "GBPUSD=X", "USDJPY=X", "USDINR=X"],
}
NAMES = {
    "^NSEI": "Nifty 50", "^NSEBANK": "Bank Nifty", "GC=F": "Gold (Intl, USD)", "SI=F": "Silver (Intl, USD)",
    "GOLDBEES.NS": "Gold ETF (India)", "SILVERBEES.NS": "Silver ETF (India)", "CL=F": "Crude Oil",
    "^GSPC": "S&P 500", "USDINR=X": "USD/INR", "EURUSD=X": "EUR/USD", "GBPUSD=X": "GBP/USD",
    "USDJPY=X": "USD/JPY", "BTC-USD": "Bitcoin", "ETH-USD": "Ethereum", "SOL-USD": "Solana",
    "BNB-USD": "BNB", "XRP-USD": "XRP", "RELIANCE.NS": "Reliance", "TCS.NS": "TCS",
    "HDFCBANK.NS": "HDFC Bank", "INFY.NS": "Infosys", "SBIN.NS": "SBI", "TATAMOTORS.NS": "Tata Motors",
}
name = lambda s: NAMES.get(s, s)
fmt = lambda p: f"{p:,.4f}" if p < 10 else f"{p:,.2f}"

# ---------------- Style ----------------
st.markdown("""
<style>
.block-container{padding-top:1.2rem;padding-bottom:3rem;max-width:1100px}
.hero{border-radius:22px;padding:22px 16px;text-align:center;color:#fff;margin:6px 0 14px;
box-shadow:0 8px 24px rgba(0,0,0,.25)}
.hero.buy{background:linear-gradient(135deg,#00c27a,#0a8f5b)}
.hero.sell{background:linear-gradient(135deg,#f0505a,#b4232a)}
.hero.hold{background:linear-gradient(135deg,#7a8494,#4b5563)}
.hero .sym{font-size:1rem;opacity:.9;letter-spacing:.5px}
.hero .sig{font-size:3.4rem;font-weight:800;letter-spacing:3px;line-height:1.1}
.hero .px{font-size:1.5rem;font-weight:600;margin-top:4px}
.hero .sub{font-size:.85rem;opacity:.85;margin-top:2px}
.stats{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px}
.stat{flex:1 1 140px;border-radius:14px;padding:12px 14px;background:rgba(128,128,128,.12);
border:1px solid rgba(128,128,128,.2)}
.stat .l{font-size:.75rem;opacity:.7}
.stat .v{font-size:1.2rem;font-weight:700}
.stat.g .v{color:#00b36b}.stat.r .v{color:#e5484d}
.mini{border-radius:16px;padding:14px;color:#fff;margin-bottom:10px}
.mini.buy{background:linear-gradient(135deg,#00c27a,#0a8f5b)}
.mini.sell{background:linear-gradient(135deg,#f0505a,#b4232a)}
.mini.hold{background:linear-gradient(135deg,#7a8494,#4b5563)}
.mini .n{font-weight:700;font-size:1rem}
.mini .s{font-size:1.5rem;font-weight:800;letter-spacing:1px}
.mini .p{font-size:.85rem;opacity:.9}
.why{padding:4px 0;font-size:.95rem}
</style>
""", unsafe_allow_html=True)

# ---------------- Indicators ----------------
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

def generate_signal(df):
    last, prev = df.iloc[-1], df.iloc[-2]
    score, reasons = 0, []
    if last.EMA_F > last.EMA_S:
        score += 1; reasons.append("📈 Trend UP (fast EMA > slow EMA)")
    else:
        score -= 1; reasons.append("📉 Trend DOWN (fast EMA < slow EMA)")
    if prev.EMA_F <= prev.EMA_S and last.EMA_F > last.EMA_S:
        score += 1; reasons.append("✅ Fresh bullish EMA crossover")
    elif prev.EMA_F >= prev.EMA_S and last.EMA_F < last.EMA_S:
        score -= 1; reasons.append("❌ Fresh bearish EMA crossover")
    if last.RSI < 30:
        score += 1; reasons.append(f"🟢 RSI {last.RSI:.0f} oversold (sasta)")
    elif last.RSI > 70:
        score -= 1; reasons.append(f"🔴 RSI {last.RSI:.0f} overbought (onek dami)")
    else:
        reasons.append(f"⚪ RSI {last.RSI:.0f} neutral")
    if last.MACD_H > 0 and last.MACD_H > prev.MACD_H:
        score += 1; reasons.append("🚀 MACD momentum barche")
    elif last.MACD_H < 0 and last.MACD_H < prev.MACD_H:
        score -= 1; reasons.append("⚠️ MACD momentum komche")
    sig = "BUY" if score >= 2 else "SELL" if score <= -2 else "HOLD"
    return sig, score, reasons

def risk_levels(price, a, sig, rr=2.0, mult=1.5):
    if sig == "BUY":
        return price - mult * a, price + mult * rr * a
    if sig == "SELL":
        return price + mult * a, price - mult * rr * a
    return None, None

# ---------------- Data ----------------
@st.cache_data(ttl=30, show_spinner=False)
def load(symbol, interval, period):
    try:
        df = yf.download(symbol, interval=interval, period=period, progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except Exception:
        return pd.DataFrame()

def telegram(token, chat_id, text):
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception:
        pass

PERIODS = {"1m": "5d", "5m": "5d", "15m": "30d", "30m": "30d", "1h": "60d", "1d": "1y"}

# ---------------- Header & controls ----------------
st.markdown("## 📈 Signal Pro")
market = st.radio("Market", list(MARKETS), horizontal=True, label_visibility="collapsed")
view = st.radio("View", ["📊 Chart & Signal", "🔎 Scanner (sob ekshathe)"], horizontal=True, label_visibility="collapsed")

with st.expander("⚙️ Settings (timeframe, EMA, alert)"):
    interval = st.select_slider("Timeframe", ["1m", "5m", "15m", "30m", "1h", "1d"], value="15m")
    c1, c2, c3 = st.columns(3)
    fast = c1.number_input("Fast EMA", 5, 100, 20)
    slow = c2.number_input("Slow EMA", 10, 300, 50)
    refresh = c3.number_input("Auto-refresh (sec, 0=off)", 0, 600, 60)
    st.caption("Telegram alert (optional): BUY/SELL signal ashle message jabe")
    tg_token = st.text_input("Bot token", type="password")
    tg_chat = st.text_input("Chat ID")
period = PERIODS[interval]

# ================= VIEW 1: Chart & Signal =================
if view.startswith("📊"):
    options = MARKETS[market]
    symbol = st.selectbox("Symbol", options, format_func=name)
    custom = st.text_input("Ba nijer symbol dao (Yahoo format, jemon TATASTEEL.NS)", "")
    symbol = custom.strip() or symbol

    df = load(symbol, interval, period)
    if df.empty or len(df) < max(slow, 30) + 2:
        st.error("Data pawa jay ni. Hoyto market ekhon bondho ba symbol bhul. Onno timeframe/symbol try koro.")
        st.stop()

    df = add_indicators(df, fast, slow)
    sig, score, reasons = generate_signal(df)
    price, a = df["Close"].iloc[-1], df["ATR"].iloc[-1]
    sl, tp = risk_levels(price, a, sig)
    cls = sig.lower()

    st.markdown(
        f'<div class="hero {cls}"><div class="sym">{name(symbol)} • {interval}</div>'
        f'<div class="sig">{sig}</div><div class="px">{fmt(price)}</div>'
        f'<div class="sub">Score {score:+d} • Last candle {df.index[-1].strftime("%d %b %H:%M")} UTC</div></div>',
        unsafe_allow_html=True)

    st.markdown(
        f'<div class="stats">'
        f'<div class="stat r"><div class="l">🛑 Stop-loss</div><div class="v">{fmt(sl) if sl else "-"}</div></div>'
        f'<div class="stat g"><div class="l">🎯 Target (1:2)</div><div class="v">{fmt(tp) if tp else "-"}</div></div>'
        f'<div class="stat"><div class="l">RSI</div><div class="v">{df["RSI"].iloc[-1]:.0f}</div></div>'
        f'</div>', unsafe_allow_html=True)

    with st.expander("🧠 Keno ei signal?", expanded=True):
        for r in reasons:
            st.markdown(f'<div class="why">{r}</div>', unsafe_allow_html=True)
        st.caption("BUY = score +2 ba beshi | SELL = score -2 ba kom | majhamajhi = HOLD")

    key = f"last_{symbol}_{interval}"
    if sig != "HOLD" and st.session_state.get(key) != sig and tg_token and tg_chat:
        telegram(tg_token, tg_chat, f"{sig} {name(symbol)} @ {fmt(price)}\nSL {fmt(sl)} | TP {fmt(tp)}")
    st.session_state[key] = sig

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=df.index, open=df.Open, high=df.High, low=df.Low, close=df.Close,
                                 name="Price", increasing_line_color="#00c27a", decreasing_line_color="#f0505a"), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df.EMA_F, name=f"EMA {fast}", line=dict(width=1.5)), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df.EMA_S, name=f"EMA {slow}", line=dict(width=1.5)), 1, 1)
    fig.add_trace(go.Scatter(x=df.index, y=df.RSI, name="RSI", line=dict(color="#a78bfa")), 2, 1)
    fig.add_hline(y=70, line_dash="dot", line_color="#f0505a", row=2, col=1)
    fig.add_hline(y=30, line_dash="dot", line_color="#00c27a", row=2, col=1)
    fig.update_layout(height=560, xaxis_rangeslider_visible=False, margin=dict(l=5, r=5, t=5, b=5),
                      legend=dict(orientation="h", y=1.04), template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

# ================= VIEW 2: Scanner =================
else:
    st.markdown(f"#### {market} — sob symbol er signal")
    syms = MARKETS[market]
    results = []
    with st.spinner("Scan hochhe..."):
        for s in syms:
            d = load(s, interval, period)
            if d.empty or len(d) < max(slow, 30) + 2:
                results.append((s, None, None, None)); continue
            d = add_indicators(d, fast, slow)
            sg, sc, _ = generate_signal(d)
            results.append((s, sg, sc, d["Close"].iloc[-1]))
            key = f"scan_{s}_{interval}"
            if sg != "HOLD" and st.session_state.get(key) != sg and tg_token and tg_chat:
                telegram(tg_token, tg_chat, f"{sg} {name(s)} @ {fmt(d['Close'].iloc[-1])}")
            st.session_state[key] = sg

    order = {"BUY": 0, "SELL": 1, "HOLD": 2, None: 3}
    results.sort(key=lambda r: order[r[1]])
    buys = sum(1 for r in results if r[1] == "BUY")
    sells = sum(1 for r in results if r[1] == "SELL")
    st.caption(f"🟢 BUY: {buys}   🔴 SELL: {sells}   ⚪ HOLD: {len(results) - buys - sells}")

    cols = st.columns(2)
    for i, (s, sg, sc, p) in enumerate(results):
        with cols[i % 2]:
            if sg is None:
                st.markdown(f'<div class="mini hold"><div class="n">{name(s)}</div><div class="p">Data nei (market bondho?)</div></div>',
                            unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="mini {sg.lower()}"><div class="n">{name(s)}</div>'
                            f'<div class="s">{sg}</div><div class="p">{fmt(p)} • score {sc:+d}</div></div>',
                            unsafe_allow_html=True)

st.warning("⚠️ Eta shudhu educational tool, financial advice noy. Real taka lagar age backtest koro, "
           "stop-loss maniye cholo, ek trade e capital er 1-2% er beshi risk nio na.")

if refresh > 0:
    time.sleep(refresh)
    st.rerun()
