import time
from datetime import datetime, timezone
import pandas as pd
import requests
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="⚡ Signal Pro LIVE",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)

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
    "GOLDBEES.NS": "Gold ETF (India)", "SILVERBEES.NS": "Silver ETF (India)",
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

PERIODS = {"1m": "5d", "5m": "5d", "15m": "30d",
           "30m": "30d", "1h": "60d", "1d": "1y"}
HTF     = {"1m": "5m", "5m": "15m", "15m": "1h",
           "30m": "1h", "1h": "1d", "1d": None}

st.markdown("""
<style>
.block-container { padding-top: 1rem; padding-bottom: 3rem; max-width: 1200px; }
.app-header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 18px 24px; border-radius: 20px;
    color: white !important; font-size: 1.7rem; font-weight: 800;
    text-align: center; margin-bottom: 8px;
    box-shadow: 0 10px 40px rgba(102,126,234,.4);
    letter-spacing: 1px;
}
.app-sub { text-align: center; opacity: .7; font-size: .85rem; margin-bottom: 16px; }
div[role="radiogroup"] { gap: 6px !important; flex-wrap: wrap !important; }
div[role="radiogroup"] > label {
    background: rgba(128,128,128,.12) !important;
    border: 1px solid rgba(128,128,128,.25) !important;
    border-radius: 12px !important;
    padding: 6px 14px !important;
    margin: 0 !important;
    cursor: pointer; transition: all 0.2s;
    font-weight: 600 !important;
}
div[role="radiogroup"] > label:hover {
    background: rgba(128,128,128,.22) !important;
    transform: translateY(-1px);
}
div[role="radiogroup"] > label:has(input:checked) {
    background: linear-gradient(135deg, #667eea, #764ba2) !important;
    border-color: transparent !important;
    color: white !important;
    box-shadow: 0 4px 14px rgba(102,126,234,.5);
}
div[role="radiogroup"] > label > div:first-child { display: none !important; }
.hero {
    border-radius: 24px; padding: 26px 20px 22px;
    text-align: center; color: white;
    position: relative; overflow: hidden;
    box-shadow: 0 15px 50px rgba(0,0,0,.3);
    animation: fadeIn .4s ease;
}
.hero.buy  { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
.hero.sell { background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%); }
.hero.hold { background: linear-gradient(135deg, #434e63 0%, #232a3a 100%); }
.hero .hdr-line {
    display: flex; justify-content: space-between; align-items: center;
    font-size: .85rem; opacity: .95; margin-bottom: 6px;
}
.hero .live-badge {
    background: rgba(0,0,0,.3); padding: 5px 12px; border-radius: 999px;
    font-size: .72rem; font-weight: 700; letter-spacing: 1px;
    display: flex; align-items: center; gap: 6px;
}
.hero .live-dot {
    width: 8px; height: 8px; border-radius: 50%; background: #ff3b3b;
    animation: pulse 1.3s infinite;
}
@keyframes pulse {
    0%   { box-shadow: 0 0 0 0 rgba(255,59,59,.7); }
    70%  { box-shadow: 0 0 0 10px rgba(255,59,59,0); }
    100% { box-shadow: 0 0 0 0 rgba(255,59,59,0); }
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(8px); }
    to   { opacity: 1; transform: translateY(0); }
}
.hero .sig-big {
    font-size: 4.2rem; font-weight: 900; letter-spacing: 6px;
    line-height: 1; text-shadow: 0 4px 20px rgba(0,0,0,.3);
    margin: 10px 0 6px;
}
.hero .price-big { font-size: 1.9rem; font-weight: 700; margin: 4px 0; }
.hero .price-big .delta {
    font-size: 1rem; opacity: .85; font-weight: 500; margin-left: 6px;
}
.hero .score-line { font-size: .8rem; opacity: .85; }
.stat-row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 10px; margin: 16px 0;
}
.stat-card {
    background: rgba(128,128,128,.10);
    border: 1px solid rgba(128,128,128,.18);
    border-radius: 14px; padding: 14px 10px;
    text-align: center;
    transition: transform .2s, border-color .2s;
}
.stat-card:hover { transform: translateY(-2px); border-color: rgba(128,128,128,.35); }
.stat-card .lbl { font-size: .7rem; opacity: .7; margin-bottom: 6px; letter-spacing: .5px; }
.stat-card .val { font-size: 1.2rem; font-weight: 800; }
.stat-card.green  .val { color: #16c784; }
.stat-card.red    .val { color: #ea3943; }
.stat-card.blue   .val { color: #667eea; }
.stat-card.purple .val { color: #a78bfa; }
.stat-card.yellow .val { color: #f5a524; }
.scan-card {
    border-radius: 18px; padding: 16px 18px;
    color: white; position: relative; margin-bottom: 12px;
    transition: transform .2s, box-shadow .2s; overflow: hidden;
}
.scan-card:hover { transform: translateY(-3px); box-shadow: 0 12px 30px rgba(0,0,0,.25); }
.scan-card.buy  { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
.scan-card.sell { background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%); }
.scan-card.hold { background: linear-gradient(135deg, #434e63 0%, #232a3a 100%); }
.scan-card .sc-head {
    display: flex; justify-content: space-between; align-items: center;
    font-weight: 700; font-size: .95rem;
}
.scan-card .sc-conf {
    background: rgba(255,255,255,.22); padding: 2px 8px;
    border-radius: 8px; font-size: .7rem;
}
.scan-card .sc-sig {
    font-size: 1.9rem; font-weight: 900; letter-spacing: 2px;
    margin: 6px 0 2px;
}
.scan-card .sc-price { font-size: .88rem; opacity: .92; }
.scan-card .conf-bar {
    height: 5px; background: rgba(255,255,255,.25);
    border-radius: 3px; margin-top: 10px; overflow: hidden;
}
.scan-card .conf-bar > div {
    height: 100%; background: white; border-radius: 3px;
    transition: width .4s;
}
.reason-item {
    padding: 7px 12px; margin: 4px 0;
    background: rgba(128,128,128,.1);
    border-left: 3px solid #667eea;
    border-radius: 6px; font-size: .9rem;
}
.countdown {
    display: flex; align-items: center; gap: 6px;
    font-family: 'Courier New', monospace;
    font-size: .85rem; font-weight: 700;
    padding: 8px 12px;
    background: rgba(128,128,128,.12);
    border: 1px solid rgba(128,128,128,.25);
    border-radius: 12px;
    justify-content: center; white-space: nowrap;
}
#MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def atr(df, n=14):
    pc = df["Close"].shift()
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-pc).abs(),
                    (df["Low"]-pc).abs()], axis=1).max(axis=1)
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
        score += 1.5; reasons.append("📈 EMA trend UP (fast > slow)")
    else:
        score -= 1.5; reasons.append("📉 EMA trend DOWN (fast < slow)")
    max_score += 2.0
    if prev.EMA_F <= prev.EMA_S and last.EMA_F > last.EMA_S:
        score += 2.0; reasons.append("✅ Fresh BULLISH EMA crossover")
    elif prev.EMA_F >= prev.EMA_S and last.EMA_F < last.EMA_S:
        score -= 2.0; reasons.append("❌ Fresh BEARISH EMA crossover")
    max_score += 1.5
    if last.RSI < 30:
        score += 1.5; reasons.append(f"🟢 RSI {last.RSI:.0f} oversold")
    elif last.RSI > 70:
        score -= 1.5; reasons.append(f"🔴 RSI {last.RSI:.0f} overbought")
    elif last.RSI < 45:
        score += 0.5; reasons.append(f"🟡 RSI {last.RSI:.0f} weak zone")
    elif last.RSI > 55:
        score -= 0.5; reasons.append(f"🟡 RSI {last.RSI:.0f} strong zone")
    max_score += 1.5
    if last.MACD_H > 0 and last.MACD_H > prev.MACD_H:
        score += 1.5; reasons.append("🚀 MACD momentum rising")
    elif last.MACD_H < 0 and last.MACD_H < prev.MACD_H:
        score -= 1.5; reasons.append("⚠️ MACD momentum falling")
    max_score += 1.0
    if prev.VOL_MA > 0 and last.Volume > prev.VOL_MA * 1.5:
        if last.Close > last.Open:
            score += 1.0; reasons.append("📊 High volume + green candle")
        else:
            score -= 1.0; reasons.append("📊 High volume + red candle")
    else:
        reasons.append("📊 Normal volume")
    if df_htf is not None and len(df_htf) > 50:
        max_score += 2.0
        h = df_htf.iloc[-1]
        if h["Close"] > h["EMA_S"]:
            score += 2.0; reasons.append("🌊 Higher-TF trend UP")
        else:
            score -= 2.0; reasons.append("🌊 Higher-TF trend DOWN")
    max_score += 1.0
    if last.BB_UP > last.BB_DN:
        pos = (last.Close - last.BB_DN) / (last.BB_UP - last.BB_DN)
        if pos < 0.12:
            score += 1.0; reasons.append("🎯 Near lower BB (bounce)")
        elif pos > 0.88:
            score -= 1.0; reasons.append("🎯 Near upper BB (resistance)")
    confidence = int(abs(score) / max_score * 100) if max_score > 0 else 0
    thr = 0.35 * max_score
    if   score >= thr:    sig = "BUY"
    elif score <= -thr:   sig = "SELL"
    else:                 sig = "HOLD"
    return sig, round(score, 1), round(max_score, 1), confidence, reasons

def risk_levels(price, a, sig, rr=2.0, mult=1.5):
    if sig == "BUY":  return price - mult*a, price + mult*rr*a
    if sig == "SELL": return price + mult*a, price - mult*rr*a
    return None, None

def seconds_to_next(interval_str):
    m = {"1m": 1, "5m": 5, "15m": 15, "30m": 30, "1h": 60, "1d": 1440}[interval_str]
    now = datetime.now(timezone.utc)
    s = now.hour*3600 + now.minute*60 + now.second
    iv = m * 60
    return iv - (s % iv)

def fmt_cd(secs):
    return f"{secs//60}:{secs%60:02d}"

@st.cache_data(ttl=25, show_spinner=False)
def load(symbol, interval, period):
    try:
        df = yf.download(symbol, interval=interval, period=period,
                         progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.dropna()
        return df if not df.empty else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

def telegram(token, chat_id, text):
    try:
        requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                      data={"chat_id": chat_id, "text": text}, timeout=10)
    except Exception:
        pass

st.markdown('<div class="app-header">⚡ Signal Pro LIVE</div>', unsafe_allow_html=True)
st.markdown('<div class="app-sub">5-minute live signals • Crypto, Stocks, Gold, Forex</div>',
            unsafe_allow_html=True)

market = st.radio("Market", list(MARKETS.keys()), horizontal=True,
                  label_visibility="collapsed")

c1, c2 = st.columns([4, 1])
with c1:
    interval = st.radio("Timeframe", ["1m", "5m", "15m", "30m", "1h", "1d"],
                        index=1, horizontal=True,
                        label_visibility="collapsed", key="tf")
with c2:
    secs = seconds_to_next(interval)
    st.markdown(f'<div class="countdown">🔴 {fmt_cd(secs)}</div>',
                unsafe_allow_html=True)
period = PERIODS[interval]

with st.expander("⚙️ Settings (EMA, Auto-refresh, Position size, Telegram)"):
    sc1, sc2, sc3 = st.columns(3)
    fast    = sc1.number_input("Fast EMA", 5, 100, 20)
    slow    = sc2.number_input("Slow EMA", 10, 300, 50)
    refresh = sc3.number_input("Auto-refresh (sec, 0=off)", 0, 600, 30,
                               help="5m timeframe er jonno 30-45s best")
    sc4, sc5 = st.columns(2)
    capital  = sc4.number_input("Capital", 1000, 10_000_000, 100_000, step=1000)
    risk_pct = sc5.number_input("Risk per trade (%)", 0.25, 5.0, 1.0, step=0.25)
    sc6, sc7 = st.columns(2)
    tg_token = sc6.text_input("Telegram Bot Token", type="password")
    tg_chat  = sc7.text_input("Telegram Chat ID")

tab_chart, tab_scan = st.tabs(["📊 Live Chart", "🔎 Scanner"])

with tab_chart:
    opt_col, cust_col = st.columns([3, 2])
    with opt_col:
        symbol = st.selectbox("Symbol", MARKETS[market], format_func=name,
                              key=f"sym_sel_{market}")
    with cust_col:
        custom = st.text_input("Custom symbol (Yahoo format)",
                               placeholder="e.g. TATASTEEL.NS", key="sym_cust")
    if custom.strip():
        symbol = custom.strip()
        st.caption(f"✅ Using custom symbol: **{symbol}**")

    with st.spinner("📡 Loading live data..."):
        df = load(symbol, interval, period)

    if df.empty or len(df) < max(slow, 30) + 2:
        st.error("❌ Data pawa jayni. Market bondho thakte pare ba symbol bhul.")
        st.stop()

    df = add_indicators(df, fast, slow)
    df_htf = None
    if HTF[interval]:
        df_htf = load(symbol, HTF[interval], PERIODS[HTF[interval]])
        if not df_htf.empty:
            df_htf = add_indicators(df_htf, fast, slow)

    sig, score, max_score, conf, reasons = generate_signal(df, df_htf)
    live_price   = df["Close"].iloc[-1]
    closed_price = df["Close"].iloc[-2]
    a = df["ATR"].iloc[-2]
    sl, tp = risk_levels(closed_price, a, sig)
    delta = (live_price - closed_price) / closed_price * 100

    st.markdown(
        f'<div class="hero {sig.lower()}">'
        f'  <div class="hdr-line">'
        f'    <div>{name(symbol)} • {interval} • Conf <b>{conf}%</b></div>'
        f'    <div class="live-badge"><span class="live-dot"></span>LIVE</div>'
        f'  </div>'
        f'  <div class="sig-big">{sig}</div>'
        f'  <div class="price-big">{fmt(live_price)} '
        f'    <span class="delta">({delta:+.2f}%)</span></div>'
        f'  <div class="score-line">Score {score:+g}/{max_score:g} • '
        f'  Candle {df.index[-2].strftime("%d %b %H:%M")} UTC</div>'
        f'</div>', unsafe_allow_html=True)

    vol_ratio = (df["Volume"].iloc[-2] / df["VOL_MA"].iloc[-2]) if df["VOL_MA"].iloc[-2] > 0 else 0
    st.markdown(
        f'<div class="stat-row">'
        f'  <div class="stat-card red"><div class="lbl">🛑 Stop-Loss</div>'
        f'    <div class="val">{fmt(sl) if sl else "–"}</div></div>'
        f'  <div class="stat-card green"><div class="lbl">🎯 Target (1:2)</div>'
        f'    <div class="val">{fmt(tp) if tp else "–"}</div></div>'
        f'  <div class="stat-card blue"><div class="lbl">💎 Confidence</div>'
        f'    <div class="val">{conf}%</div></div>'
        f'  <div class="stat-card purple"><div class="lbl">📊 RSI</div>'
        f'    <div class="val">{df["RSI"].iloc[-2]:.0f}</div></div>'
        f'  <div class="stat-card yellow"><div class="lbl">📈 Vol Ratio</div>'
        f'    <div class="val">{vol_ratio:.2f}x</div></div>'
        f'</div>', unsafe_allow_html=True)

    if sl and sig != "HOLD":
        risk_amt = capital * risk_pct / 100
        per_unit = abs(closed_price - sl)
        if per_unit > 0:
            units = risk_amt / per_unit
            st.info(f"💰 **Position Size:** ~{units:,.2f} units → "
                    f"risk {fmt(risk_amt)} ({risk_pct}% of {fmt(capital)})  |  "
                    f"SL {fmt(sl)}  |  TP {fmt(tp)}")

    with st.expander("🧠 Keno ei signal? (reasoning)", expanded=False):
        for r in reasons:
            st.markdown(f'<div class="reason-item">{r}</div>', unsafe_allow_html=True)
        st.caption("Confidence = (|score| / max_score) × 100. "
                   "BUY ≥ +35% • SELL ≤ −35% • nahole HOLD")

    log_key  = f"log_{symbol}_{interval}"
    last_key = f"last_{symbol}_{interval}"
    history  = st.session_state.setdefault(log_key, [])
    prev_sig = st.session_state.get(last_key)
    now_str  = datetime.now(timezone.utc).strftime("%H:%M:%S")

    if prev_sig is not None and prev_sig != sig:
        history.insert(0, {"t": now_str, "from": prev_sig, "to": sig, "c": conf})
        st.toast(f"🔔 {name(symbol)}: {prev_sig} → {sig} ({conf}%)", icon="⚡")
        if tg_token and tg_chat:
            telegram(tg_token, tg_chat,
                     f"🔔 SIGNAL CHANGE\n{name(symbol)} {interval}\n"
                     f"{prev_sig} → {sig}\nPrice {fmt(live_price)} | Conf {conf}%\n"
                     f"SL {fmt(sl)} | TP {fmt(tp)}")
    st.session_state[last_key] = sig

    if history:
        with st.expander(f"📝 Signal Log ({len(history)})"):
            for h in history[:8]:
                st.caption(f"🕐 {h['t']} UTC — {h['from']} → **{h['to']}** "
                           f"(conf {h['c']}%)")

    cdf = df.tail(200)
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True,
                        row_heights=[0.62, 0.20, 0.18], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=cdf.index, open=cdf.Open, high=cdf.High,
                                 low=cdf.Low, close=cdf.Close, name="Price",
                                 increasing_line_color="#16c784",
                                 decreasing_line_color="#ea3943"), 1, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.EMA_F, name=f"EMA {fast}",
                             line=dict(width=1.4, color="#667eea")), 1, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.EMA_S, name=f"EMA {slow}",
                             line=dict(width=1.4, color="#f5a524")), 1, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.BB_UP, name="BB up",
                             line=dict(width=0.7, color="rgba(150,150,150,.4)")), 1, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.BB_DN, name="BB low",
                             line=dict(width=0.7, color="rgba(150,150,150,.4)"),
                             fill="tonexty",
                             fillcolor="rgba(150,150,150,.05)"), 1, 1)
    colors = ["#16c784" if c >= o else "#ea3943"
              for o, c in zip(cdf.Open, cdf.Close)]
    fig.add_trace(go.Bar(x=cdf.index, y=cdf.Volume, name="Vol",
                         marker_color=colors, showlegend=False), 2, 1)
    fig.add_trace(go.Scatter(x=cdf.index, y=cdf.RSI, name="RSI",
                             line=dict(color="#a78bfa")), 3, 1)
    fig.add_hline(y=70, line_dash="dot", line_color="#ea3943", row=3, col=1)
    fig.add_hline(y=30, line_dash="dot", line_color="#16c784", row=3, col=1)
    if sl and tp:
        fig.add_hline(y=sl, line_dash="dash", line_color="#ea3943", row=1, col=1,
                      annotation_text=f"SL {fmt(sl)}", annotation_position="left")
        fig.add_hline(y=tp, line_dash="dash", line_color="#16c784", row=1, col=1,
                      annotation_text=f"TP {fmt(tp)}", annotation_position="left")
    fig.update_layout(height=680, xaxis_rangeslider_visible=False,
                      margin=dict(l=5, r=5, t=10, b=5),
                      legend=dict(orientation="h", y=1.04),
                      template="plotly_dark",
                      paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

with tab_scan:
    st.markdown(f"#### {market} — live scan ({interval})")
    secs = seconds_to_next(interval)
    st.caption(f"⏱ Next candle in {fmt_cd(secs)} • Confidence-based ranking")

    syms = MARKETS[market]
    results = []
    with st.spinner(f"📡 Scanning {len(syms)} symbols..."):
        for s in syms:
            d = load(s, interval, period)
            if d.empty or len(d) < max(slow, 30) + 2:
                results.append((s, None, None, None, None, 0)); continue
            d = add_indicators(d, fast, slow)
            htf = None
            if HTF[interval]:
                htf = load(s, HTF[interval], PERIODS[HTF[interval]])
                if not htf.empty:
                    htf = add_indicators(htf, fast, slow)
            sg, sc, ms, cf, _ = generate_signal(d, htf)
            live_p = d["Close"].iloc[-1]
            chg = (live_p - d["Close"].iloc[-2]) / d["Close"].iloc[-2] * 100
            k = f"scan_{s}_{interval}"
            prev = st.session_state.get(k)
            if prev is not None and prev != sg and sg != "HOLD":
                st.toast(f"⚡ {name(s)}: {sg} ({cf}%)", icon="🔔")
                if tg_token and tg_chat:
                    telegram(tg_token, tg_chat,
                             f"⚡ {sg} {name(s)} @ {fmt(live_p)} | Conf {cf}%")
            st.session_state[k] = sg
            results.append((s, sg, sc, cf, live_p, chg))

    order = {"BUY": 0, "SELL": 1, "HOLD": 2, None: 3}
    results.sort(key=lambda r: (order[r[1]], -(r[3] or 0)))
    buys  = sum(1 for r in results if r[1] == "BUY")
    sells = sum(1 for r in results if r[1] == "SELL")
    holds = len(results) - buys - sells
    st.markdown(
        f'<div class="stat-row">'
        f'  <div class="stat-card green"><div class="lbl">🟢 BUY</div>'
        f'    <div class="val">{buys}</div></div>'
        f'  <div class="stat-card red"><div class="lbl">🔴 SELL</div>'
        f'    <div class="val">{sells}</div></div>'
        f'  <div class="stat-card"><div class="lbl">⚪ HOLD</div>'
        f'    <div class="val">{holds}</div></div>'
        f'</div>', unsafe_allow_html=True)

    cols = st.columns(2)
    for i, (s, sg, sc, cf, p, chg) in enumerate(results):
        with cols[i % 2]:
            if sg is None:
                st.markdown(
                    f'<div class="scan-card hold">'
                    f'  <div class="sc-head"><span>{name(s)}</span></div>'
                    f'  <div class="sc-sig">—</div>'
                    f'  <div class="sc-price">No data (market closed?)</div>'
                    f'</div>', unsafe_allow_html=True)
            else:
                st.markdown(
                    f'<div class="scan-card {sg.lower()}">'
                    f'  <div class="sc-head">'
                    f'    <span>{name(s)}</span>'
                    f'    <span class="sc-conf">{cf}%</span>'
                    f'  </div>'
                    f'  <div class="sc-sig">{sg}</div>'
                    f'  <div class="sc-price">{fmt(p)} ({chg:+.2f}%) • score {sc:+g}</div>'
                    f'  <div class="conf-bar"><div style="width:{cf}%"></div></div>'
                    f'</div>', unsafe_allow_html=True)

st.warning("⚠️ **Educational tool only — NOT financial advice.** "
           "5m signals are fast & noisy. Always use stop-loss, risk only 1–2% per trade.")
st.caption(f"🕐 Last update: {datetime.now(timezone.utc).strftime('%d %b %Y %H:%M:%S')} UTC")

if refresh > 0:
    time.sleep(refresh)
    st.rerun()