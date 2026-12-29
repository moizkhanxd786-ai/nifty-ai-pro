import streamlit as st
import yfinance as yf
import pandas as pd
import streamlit.components.v1 as components
import time

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.markdown("<h2 style='text-align:center'>NIFTY AI PRO</h2>", unsafe_allow_html=True)
symbols = {"NIFTY 50": ("^NSEI", "NSE:NIFTY"), "SENSEX": ("^BSESN", "BSE:SENSEX"), "ULTRATECH": ("ULTRACEMCO.NS", "NSE:ULTRACEMCO")}
name = st.selectbox("Select Karo", list(symbols.keys()))
auto = st.checkbox("Auto Refresh har 60 second", value=True)
yahoo_sym, tv_sym = symbols[name]
if "lock" not in st.session_state:
    st.session_state.lock = None
if st.button("Signal Lock Reset Karo"):
    st.session_state.lock = None

@st.cache_data(ttl=60)
def get_data(sym, interval):
    df = yf.download(sym, period="5d", interval=interval, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna()
    return df[df.index.date == df.index[-1].date()]

@st.cache_data(ttl=120)
def world_market():
    items = {"Dow":"^DJI","Nas":"^IXIC","SP":"^GSPC","Nik":"^N225","Hang":"^HSI","Vix":"^INDIAVIX","Crude":"CL=F","Dollar":"INR=X"}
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
score = sum((-1 if v > 0.2 else 1 if v < -0.2 else 0) if k in ["Vix","Dollar","Crude"] else (1 if v > 0.1 else -1 if v < -0.1 else 0) for k, v in world.items())

try:
    df = get_data(yahoo_sym, "1m")
    df5 = get_data(yahoo_sym, "5m")
    close = df["Close"]
    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()
    ema9_5 = df5["Close"].ewm(span=9).mean()
    ema21_5 = df5["Close"].ewm(span=21).mean()
    trend5 = 1 if float(ema9_5.iloc[-1]) > float(ema21_5.iloc[-1]) else -1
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
    points = score + (2 if price > vw else -2) + (2 if e9 > e21 else -2) + (1 if r >= 54 else -1 if r <= 46 else 0) + (2 if price > swing_high else -2 if price < swing_low else 0) + trend5

    lock = st.session_state.lock
    if lock and lock["name"] == name:
        signal, color, entry, sl, target1, target2 = lock["signal"], lock["color"], lock["entry"], lock["sl"], lock["target1"], lock["target2"]
        if "CALL" in signal and price >= target1:
            signal, color = "TARGET 1 HIT - EXIT", "#00c853"
        elif "PUT" in signal and price <= target1:
            signal, color = "TARGET 1 HIT - EXIT", "#00c853"
        elif "CALL" in signal and price <= sl:
            signal, color = "SL HIT - EXIT", "#616161"
        elif "PUT" in signal and price >= sl:
            signal, color = "SL HIT - EXIT", "#616161"
    else:
        if points >= 5 and trend5 == 1 and r < 70:
            signal, color, entry, sl = "CONFIRM CALL - ENTRY", "#00c853", price, swing_low
            target1, target2 = entry + t1, entry + t2
            st.session_state.lock = {"name":name,"signal":signal,"color":color,"entry":entry,"sl":sl,"target1":target1,"target2":target2}
        elif points >= 1:
            signal, color, entry, sl = "CALL - Taiyaar Raho", "#2e7d32", swing_high, swing_low
            target1, target2 = entry + t1, entry + t2
        elif points <= -5 and trend5 == -1 and r > 30:
            signal, color, entry, sl = "CONFIRM PUT - ENTRY", "#d50000", price, swing_high
            target1, target2 = entry - t1, entry - t2
            st.session_state.lock = {"name":name,"signal":signal,"color":color,"entry":entry,"sl":sl,"target1":target1,"target2":target2}
        elif points <= -1:
            signal, color, entry, sl = "PUT - Taiyaar Raho", "#b71c1c", swing_low, swing_high
            target1, target2 = entry - t1, entry - t2
        else:
            signal, color, entry, sl, target1, target2 = "WAIT", "#f9a825", price, price, price, price

    html = f"""
    <div style="background:{color};color:white;text-align:center;padding:16px;border-radius:14px">
      <div style="font-size:32px;font-weight:900">{signal}</div>
      <div style="font-size:17px">Score: {points:+d} | World: {score:+d} | 5Min Trend: {'UP' if trend5==1 else 'DOWN'}</div>
    </div>
    <h1 style="text-align:center;margin:8px">{name} {price:,.0f}</h1>
    <p style="text-align:center;font-size:17px">RSI {r:.1f} | EMA9 {e9:,.0f} | EMA21 {e21:,.0f} | VWAP {vw:,.0f}</p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
      <div style="background:#263238;color:white;text-align:center;padding:12px;border-radius:12px">ENTRY<div style="font-size:30px;font-weight:900">{entry:,.0f}</div></div>
      <div style="background:#4e342e;color:white;text-align:center;padding:12px;border-radius:12px">SL / EXIT<div style="font-size:30px;font-weight:900">{sl:,.0f}</div></div>
      <div style="background:#1b5e20;color:white;text-align:center;padding:12px;border-radius:12px">TARGET 1<div style="font-size:30px;font-weight:900">{target1:,.0f}</div></div>
      <div style="background:#004d40;color:white;text-align:center;padding:12px;border-radius:12px">TARGET 2<div style="font-size:30px;font-weight:900">{target2:,.0f}</div></div>
    </div>"""
    st.markdown(html, unsafe_allow_html=True)
    st.caption("Last candle: " + str(df.index[-1]))
    st.write("World: " + " | ".join([f"{k} {v:+.2f}%" for k, v in world.items()]))
except Exception as e:
    st.error("Data abhi nahi aa raha. Refresh dabao.")
    st.write(e)

st.subheader("Professional Chart")
tv_html = f"""<div style="height:560px;width:100%"><div id="tv_chart" style="height:100%;width:100%"></div><script src="https://s3.tradingview.com/tv.js"></script><script>new TradingView.widget({{"autosize":true,"symbol":"{tv_sym}","interval":"1","timezone":"Asia/Kolkata","theme":"dark","style":"1","locale":"en","backgroundColor":"#131722","gridColor":"#2a2e39","allow_symbol_change":true,"studies":["STD;EMA","STD;VWAP","STD;RSI"],"container_id":"tv_chart"}});</script></div>"""
components.html(tv_html, height=580)
if st.button("Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
if auto:
    time.sleep(60)
    st.cache_data.clear()
    st.rerun()
