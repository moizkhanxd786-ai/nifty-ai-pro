import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.title("📈 NIFTY AI PRO")
st.caption("Har 1 minute Refresh dabao. Data Yahoo se hai, thoda delayed ho sakta hai.")

symbols = {"NIFTY 50": "^NSEI", "SENSEX": "^BSESN", "ULTRATECH": "ULTRACEMCO.NS"}
name = st.selectbox("Select Karo", list(symbols.keys()))

@st.cache_data(ttl=60)
def get_data(sym):
    df = yf.download(sym, period="2d", interval="1m", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna()

try:
    df = get_data(symbols[name])
    close = df["Close"]
    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rsi = 100 - (100 / (1 + gain / loss))
    vwap = (df["Close"] * df["Volume"]).cumsum() / df["Volume"].cumsum()

    price = float(close.iloc[-1])
    r = float(rsi.iloc[-1])
    e9, e21, vw = float(ema9.iloc[-1]), float(ema21.iloc[-1]), float(vwap.iloc[-1])
    swing_high = float(df["High"].tail(5).max())
    swing_low = float(df["Low"].tail(5).min())

    st.metric(name, f"₹{price:,.2f}", f"RSI {r:.1f}")
    st.write(f"EMA 9: {e9:,.2f} | EMA 21: {e21:,.2f} | VWAP: {vw:,.2f}")
    st.write(f"5 Candle High: {swing_high:,.2f} | Low: {swing_low:,.2f}")
    st.caption("Last candle: " + str(df.index[-1]))

    bullish = price > vw and e9 > e21 and r >= 54
    bearish = price < vw and e9 < e21 and r <= 46
    breakout_up = price >= swing_high
    breakout_down = price <= swing_low

    st.subheader("Smart Decision Engine")
    if bullish and breakout_up:
        st.success("CONFIRM - CALL | ENTRY ready")
        st.write(f"Entry: {price:,.0f} | SL: {swing_low:,.0f} | Target 1: +30 points | Target 2: +60 points")
    elif bearish and breakout_down:
        st.error("CONFIRM - PUT | ENTRY ready")
        st.write(f"Entry: {price:,.0f} | SL: {swing_high:,.0f} | Target 1: -30 points | Target 2: -60 points")
    elif bullish:
        st.info("CALL bias hai, lekin CONFIRM nahi. WAIT karo breakout ka.")
        st.write("Entry: WAIT | SL: WAIT | Target 1: WAIT | Target 2: WAIT")
    elif bearish:
        st.info("PUT bias hai, lekin CONFIRM nahi. WAIT karo breakdown ka.")
        st.write("Entry: WAIT | SL: WAIT | Target 1: WAIT | Target 2: WAIT")
    else:
        st.warning("WAIT - Confirmation abhi nahi mila")
        st.write("Entry: WAIT | SL: WAIT | Target 1: WAIT | Target 2: WAIT")

    fig = go.Figure(data=[go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"])])
    fig.add_trace(go.Scatter(x=df.index, y=ema9, name="EMA 9"))
    fig.add_trace(go.Scatter(x=df.index, y=ema21, name="EMA 21"))
    fig.update_layout(height=450, xaxis_rangeslider_visible=False)
    st.plotly_chart(fig, use_container_width=True)

except Exception as e:
    st.error("Data abhi nahi aa raha. Market band ho sakta hai, Refresh dabao.")
    st.write(e)

if st.button("🔄 Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
