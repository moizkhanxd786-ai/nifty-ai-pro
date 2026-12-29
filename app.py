import streamlit as st
import yfinance as yf
import pandas as pd
import streamlit.components.v1 as components
import time

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.markdown("<h2 style='text-align:center'>📈 NIFTY AI PRO</h2>", unsafe_allow_html=True)

symbols = {
    "NIFTY 50": ("^NSEI", "NSE:NIFTY"),
    "SENSEX": ("^BSESN", "BSE:SENSEX"),
    "ULTRATECH": ("ULTRACEMCO.NS", "NSE:ULTRACEMCO"),
}
name = st.selectbox("Select Karo", list(symbols.keys()))
auto = st.checkbox("Auto Refresh har 60 second", value=True)
yahoo_sym, tv_sym = symbols[name]

@st.cache_data(ttl=60)
def get_data(sym):
    df = yf.download(sym, period="5d", interval="1m", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna()
    return df[df.index.date == df.index[-1].date()]

@st.cache_data(ttl=120)
def world_market():
    items = {"Dow":"^DJI","【entity-NASDAQ¦canonical_name=NASDAQ】":"^IXIC","S&P":"^GSPC","【entity-Nikkei¦canonical_name=Nikkei】":"^N225","HangSeng":"^HSI","【entity-VIX¦canonical_name=VIX】":"^INDIAVIX","Crude":"CL=F","USDINR":"INR=X"}
    result = {}
    for label, sym in items.items():
        try:
            d = yf.download(sym, period="2d", interval="5m", progress=False)
            if isinstance(d.columns, pd.MultiIndex):
                d.columns = d.columns.get_level_values(0)
            d = d.dropna()
            result[label] = (float(d["Close"].iloc[-1]) / float(d["Close"].iloc[0]) - 1) * 100
        except:
            result[label] = 0
    return result

world = world_market()
score = 0
for k, v in world.items():
    if k in ["【entity-VIX¦canonical_name=VIX】", "USDINR", "Crude"]:
        score += -1 if v > 0.2 else 1 if v < -0.2 else 0
    else:
        score += 1 if v > 0.1 else -1 if v < -0.1 else 0

try:
    df = get_data(yahoo_sym)
    close = df["Close"]
    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rsi = 100 - (100 / (1 + gain / loss))
    typical = (df["High"] + df["Low"] + df["Close"]) / 3
    vwap = (typical * df["Volume"]).cumsum() / df["Volume"].cumsum() if df["Volume"].sum() > 0 else typical.expanding().mean()
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-close.shift()).abs(), (df["Low"]-close.shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])
    price = float(close.iloc[-1])
    r = float(rsi.iloc[-1])
    e9, e21, vw = float(ema9.iloc[-1]), float(ema21.iloc[-1]), float(vwap.iloc[-1])
    swing_high = float(df["High"].iloc[-6:-1].max())
    swing_low = float(df["Low"].iloc[-6:-1].min())
    t1 = max(round(atr * 4), 15)
    t2 = max(round(atr * 8), 30)
    if name == "SENSEX":
        t1, t2 = t1 * 3, t2 * 3

    points = score
    points += 2 if price > vw else -2
    points += 2 if e9 > e21 else -2
    points += 1 if r >= 54 else -1 if r <= 46 else 0
    points += 2 if price > swing_high else -2 if price < swing_low else 0

    if points >= 4:
        signal, color, entry, sl = "🟢 CONFIRM CALL - ENTRY", "#00c853", price, swing_low
        target1, target2 = entry + t1, entry + t2
    elif points >= 1:
        signal, color, entry, sl = "🟢 CALL - Taiyaar Raho", "#2e7d32", swing_high, swing_low
        target1, target2 = entry + t1, entry + t2
    elif points <= -4:
        signal, color, entry, sl = "🔴 CONFIRM PUT - ENTRY", "#d50000", price, swing_high
        target1, target2 = entry - t1, entry - t2
    elif points <= -1:
        signal, color, entry, sl = "🔴 PUT - Taiyaar Raho", "#b71c1c", swing_low, swing_high
        target1, target2 = entry - t1, entry - t2
    else:
        signal, color, entry, sl, target1, target2 = "🟡 WAIT", "#f9a825", price, price, price, price

    st.markdown(f"<div style='background:{color};color:white;text-align:center;padding:18px;border-radius:14px'><div style='font-size:34px;font-weight:900'>{signal}</div><div style='font-size:18px'>Score: {points:+d} | World: {score:+d}</div></div>", unsafe_allow_html=True)
    st.markdown(f"<h1 style='text-align:center'>{name} ₹{price:,.0f}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='text-align:center;font-size:18px'>RSI {r:.1f} | EMA9 {e9:,.0f} | EMA21 {e21:,.0f} | VWAP {vw:,.0f}</p>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    c1.markdown(f"<div style='background:#263238;color:white;text-align:center;padding:14px;border-radius:12px'><div>ENTRY</div><div style='font-size:32px;font-weight:900'>{entry:,.0f}</div></div>", unsafe_allow_html=True)
    c2.markdown(f"<div style='background:#4e342e;color:white;text-align:center;padding:14px;border-radius:12px'><div>SL / EXIT</div><div style='font-size:32px;font-weight:900'>{sl:,.0f}</div></div>", unsafe_allow_html=True)
    c3, c4 = st.columns(2)
    c3.markdown(f"<div style='background:#1b5e20;color:white;text-align:center;padding:14px;border-radius:12px'><div>TARGET 1</div><div style='font-size:32px;font-weight:900'>{target1:,.0f}</div></div>", unsafe_allow_html=True)
    c4.markdown(f"<div style='background:#004d40;color:white;text-align:center;padding:14px;border-radius:12px'><div>TARGET 2</div><div style='font-size:32px;font-weight:900'>{target2:,.0f}</div></div>", unsafe_allow_html=True)

    st.caption("Last candle: " + str(df.index[-1]) + f" | ATR {atr:.1f}")
    st.write("🌍 World: " + " | ".join([f"{k} {v:+.2f}%" for k, v in world.items()]))

except Exception as e:
    st.error("Data abhi nahi aa raha. Refresh dabao.")
    st.write(e)

st.subheader("Professional Chart")
tv_html = f"""<div style="height:560px;width:100%"><div id="tv_chart" style="height:100%;width:100%"></div><script src="https://s3.tradingview.com/tv.js"></script><script>new TradingView.widget({{"autosize":true,"symbol":"{tv_sym}","interval":"1","timezone":"Asia/Kolkata","theme":"dark","style":"1","locale":"en","backgroundColor":"#131722","gridColor":"#2a2e39","allow_symbol_change":true,"studies":["STD;EMA","STD;VWAP","STD;RSI"],"container_id":"tv_chart"}});</script></div>"""
components.html(tv_html, height=580)

if st.button("🔄 Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
if auto:
    time.sleep(60)
    st.cache_data.clear()
    st.rerun()
