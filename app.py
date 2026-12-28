import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import time

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.title("📈 NIFTY AI PRO")
st.caption("Data 【entity-Yahoo¦canonical_name=Yahoo】 se hai, thoda delayed ho sakta hai. SAHI live baad me jodege.")

symbols = {"NIFTY 50": "^NSEI", "SENSEX": "^BSESN", "ULTRATECH": "ULTRACEMCO.NS"}
name = st.selectbox("Select Karo", list(symbols.keys()))
auto = st.checkbox("Auto Refresh har 60 second")

@st.cache_data(ttl=60)
def get_data(sym):
    df = yf.download(sym, period="5d", interval="1m", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df = df.dropna()
    last_day = df.index[-1].date()
    return df[df.index.date == last_day]

try:
    df = get_data(symbols[name])
    close = df["Close"]
    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rsi = 100 - (100 / (1 + gain / loss))
    typical = (df["High"] + df["Low"] + df["Close"]) / 3
    if df["Volume"].sum() > 0:
        vwap = (typical * df["Volume"]).cumsum() / df["Volume"].cumsum()
    else:
        vwap = typical.expanding().mean()
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-close.shift()).abs(), (df["Low"]-close.shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])

    price = float(close.iloc[-1])
    r = float(rsi.iloc[-1])
    e9, e21, vw = float(ema9.iloc[-1]), float(ema21.iloc[-1]), float(vwap.iloc[-1])
    swing_high = float(df["High"].iloc[-6:-1].max())
    swing_low = float(df["Low"].iloc[-6:-1].min())
    t1_points = max(round(atr * 4), 15)
    t2_points = max(round(atr * 8), 30)
    if name == "SENSEX":
        t1_points, t2_points = t1_points * 3, t2_points * 3

    st.metric(name, f"₹{price:,.2f}", f"RSI {r:.1f}")
    st.write(f"EMA 9: {e9:,.2f} | EMA 21: {e21:,.2f} | VWAP: {vw:,.2f} | ATR: {atr:.2f}")
    st.write(f"Pichhli 5 Candle High: {swing_high:,.2f} | Low: {swing_low:,.2f}")
    st.caption("Last candle: " + str(df.index[-1]))

    bullish = price > vw and e9 > e21 and r >= 54
    bearish = price < vw and e9 < e21 and r <= 46

    st.subheader("Smart Decision Engine")
    if bullish and price > swing_high:
        st.success("CONFIRM - CALL | ENTRY ready")
        st.write(f"Entry: {price:,.0f} | SL: {swing_low:,.0f} | Target 1: {price+t1_points:,.0f} (+{t1_points} points) | Target 2: {price+t2_points:,.0f} (+{t2_points} points)")
    elif bearish and price < swing_low:
        st.error("CONFIRM - PUT | ENTRY ready")
        st.write(f"Entry: {price:,.0f} | SL: {swing_high:,.0f} | Target 1: {price-t1_points:,.0f} (-{t1_points} points) | Target 2: {price-t2_points:,.0f} (-{t2_points} points)")
    elif bullish:
        st.info(f"CALL bias hai, CONFIRM ke liye {swing_high:,.0f} ke upar close chahiye. Abhi WAIT.")
    elif bearish:
        st.info(f"PUT bias hai, CONFIRM ke liye {swing_low:,.0f} ke neeche close chahiye. Abhi WAIT.")
    else:
        st.warning("WAIT - Confirmation abhi nahi mila")

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.8, 0.2], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"], name="Candle", increasing_line_color="#00c853", increasing_fillcolor="#00c853", decreasing_line_color="#ff1744", decreasing_fillcolor="#ff1744"), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=ema9, name="EMA 9", line=dict(color="#29b6f6", width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=ema21, name="EMA 21", line=dict(color="#ff9100", width=1.5)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=vwap, name="VWAP", line=dict(color="#ab47bc", width=1.5, dash="dot")), row=1, col=1)
    colors = ["#00c853" if c >= o else "#ff1744" for c, o in zip(df["Close"], df["Open"])]
    fig.add_trace(go.Bar(x=df.index, y=df["Volume"], name="Volume", marker_color=colors), row=2, col=1)
    fig.add_hline(y=price, line_dash="dash", line_color="white", row=1, col=1)
    fig.update_layout(height=520, template="plotly_dark", paper_bgcolor="#131722", plot_bgcolor="#131722", xaxis_rangeslider_visible=False, dragmode=False, margin=dict(l=5, r=5, t=30, b=5), legend=dict(orientation="h", y=1.08), hovermode="x unified")
    fig.update_xaxes(fixedrange=True, showgrid=True, gridcolor="#2a2e39")
    fig.update_yaxes(fixedrange=True, showgrid=True, gridcolor="#2a2e39", side="right")
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "scrollZoom": False, "doubleClick": False, "staticPlot": False})

except Exception as e:
    st.error("Data abhi nahi aa raha. Refresh dabao.")
    st.write(e)

if st.button("🔄 Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
if auto:
    time.sleep(60)
    st.cache_data.clear()
    st.rerun()
