import streamlit as st
import yfinance as yf
import pandas as pd
import streamlit.components.v1 as components
import time

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.title("📈 NIFTY AI PRO")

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
    items = {"Dow Jones":"^DJI","NASDAQ":"^IXIC","S&P 500":"^GSPC","Nikkei":"^N225","Hang Seng":"^HSI","India VIX":"^INDIAVIX","Crude Oil":"CL=F","USD/INR":"INR=X"}
    result = {}
    for label, sym in items.items():
        try:
            d = yf.download(sym, period="2d", interval="5m", progress=False)
            if isinstance(d.columns, pd.MultiIndex):
                d.columns = d.columns.get_level_values(0)
            d = d.dropna()
            change = (float(d["Close"].iloc[-1]) / float(d["Close"].iloc[0]) - 1) * 100
            result[label] = change
        except:
            result[label] = 0
    return result

world = world_market()
score = 0
for k, v in world.items():
    if k in ["India VIX", "USD/INR", "Crude Oil"]:
        score += -1 if v > 0.2 else 1 if v < -0.2 else 0
    else:
        score += 1 if v > 0.1 else -1 if v < -0.1 else 0

st.subheader("🌍 World Market Analysis")
cols = st.columns(4)
for i, (k, v) in enumerate(world.items()):
    cols[i % 4].metric(k, f"{v:+.2f}%")
st.info(f"Global Score: {score:+d} | {'Bullish' if score > 0 else 'Bearish' if score < 0 else 'Neutral'}")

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

    st.metric(name, f"₹{price:,.2f}", f"RSI {r:.1f}")
    st.write(f"EMA 9: {e9:,.2f} | EMA 21: {e21:,.2f} | VWAP: {vw:,.2f} | ATR: {atr:.2f}")
    st.caption("Last candle: " + str(df.index[-1]))

    points = score
    points += 2 if price > vw else -2
    points += 2 if e9 > e21 else -2
    points += 1 if r >= 54 else -1 if r <= 46 else 0
    points += 2 if price > swing_high else -2 if price < swing_low else 0

    st.subheader("🎯 Smart Entry Exit Assistant")
    st.write(f"Total Score: {points:+d} (World + Trend + RSI + Breakout)")
    if points >= 4:
        st.success("CONFIRM - CALL | ENTRY")
        st.write(f"**Entry:** {price:,.0f} | **SL:** {swing_low:,.0f} | **Target 1:** {price+t1:,.0f} (+{t1} points) | **Target 2:** {price+t2:,.0f} (+{t2} points)")
        st.write(f"**EXIT:** Price {vw:,.0f} (VWAP) ke neeche jaye ya RSI 46 ke neeche jaye to bahar niklo")
    elif points >= 1:
        st.info("CALL bias hai, ENTRY ke liye taiyaar raho")
        st.write(f"**Entry Trigger:** {swing_high:,.0f} ke upar | **SL:** {swing_low:,.0f} | **Target 1:** +{t1} points | **Target 2:** +{t2} points")
    elif points <= -4:
        st.error("CONFIRM - PUT | ENTRY")
        st.write(f"**Entry:** {price:,.0f} | **SL:** {swing_high:,.0f} | **Target 1:** {price-t1:,.0f} (-{t1} points) | **Target 2:** {price-t2:,.0f} (-{t2} points)")
        st.write(f"**EXIT:** Price {vw:,.0f} (VWAP) ke upar jaye ya RSI 54 ke upar jaye to bahar niklo")
    elif points <= -1:
        st.info("PUT bias hai, ENTRY ke liye taiyaar raho")
        st.write(f"**Entry Trigger:** {swing_low:,.0f} ke neeche | **SL:** {swing_high:,.0f} | **Target 1:** -{t1} points | **Target 2:** -{t2} points")
    else:
        st.warning("WAIT - Dono side barabar hai")

except Exception as e:
    st.error("Data abhi nahi aa raha. Refresh dabao.")
    st.write(e)

st.subheader("Professional Chart")
tv_html = f"""
<div style="height:560px;width:100%"><div id="tv_chart" style="height:100%;width:100%"></div>
<script src="https://s3.tradingview.com/tv.js"></script>
<script>new TradingView.widget({{"autosize":true,"symbol":"{tv_sym}","interval":"1","timezone":"Asia/Kolkata","theme":"dark","style":"1","locale":"en","backgroundColor":"#131722","gridColor":"#2a2e39","allow_symbol_change":true,"studies":["STD;EMA","STD;VWAP","STD;RSI"],"container_id":"tv_chart"}});</script></div>
"""
components.html(tv_html, height=580)

if st.button("🔄 Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
if auto:
    time.sleep(60)
    st.cache_data.clear()
    st.rerun()
