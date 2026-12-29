import streamlit as st
import yfinance as yf
import pandas as pd
import streamlit.components.v1 as components
import time, requests

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.markdown("<h2 style='text-align:center'>NIFTY AI PRO</h2>", unsafe_allow_html=True)
symbols = {"NIFTY 50": ("^NSEI", "【entity-NSE¦canonical_name=NSE】:NIFTY", "NIFTY"), "SENSEX": ("^BSESN", "BSE:SENSEX", "SENSEX"), "ULTRATECH": ("ULTRACEMCO.NS", "【entity-NSE¦canonical_name=NSE】:ULTRACEMCO", "ULTRACEMCO")}
name = st.selectbox("Select Karo", list(symbols.keys()))
auto = st.checkbox("Auto Refresh har 60 second", value=True)
yahoo_sym, tv_sym, nse_sym = symbols[name]
if "lock" not in st.session_state:
    st.session_state.lock = None
if "history" not in st.session_state:
    st.session_state.history = []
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

@st.cache_data(ttl=900)
def fii_dii():
    try:
        h = {"User-Agent":"Mozilla/5.0","Accept":"application/json"}
        s = requests.Session()
        s.get("https://www.nseindia.com", headers=h, timeout=5)
        data = s.get("https://www.nseindia.com/api/fiidiiTradeReact", headers=h, timeout=5).json()
        return [(x.get("category"), x.get("netValue")) for x in data]
    except:
        return []

@st.cache_data(ttl=180)
def option_chain(sym):
    try:
        h = {"User-Agent":"Mozilla/5.0","Accept":"application/json"}
        s = requests.Session()
        s.get("https://www.nseindia.com", headers=h, timeout=5)
        url = f"https://www.nseindia.com/api/option-chain-indices?symbol={sym}" if sym in ["NIFTY","SENSEX"] else f"https://www.nseindia.com/api/option-chain-equities?symbol={sym}"
        data = s.get(url, headers=h, timeout=5).json()
        rows = data["records"]["data"]
        ce_oi = sum(r.get("CE",{}).get("openInterest",0) for r in rows)
        pe_oi = sum(r.get("PE",{}).get("openInterest",0) for r in rows)
        max_ce = max(rows, key=lambda r: r.get("CE",{}).get("openInterest",0))
        max_pe = max(rows, key=lambda r: r.get("PE",{}).get("openInterest",0))
        return {"pcr": pe_oi/ce_oi if ce_oi else 0, "resistance": max_ce["strikePrice"], "support": max_pe["strikePrice"], "expiry": data["records"]["expiryDates"][0]}
    except:
        return None

def supertrend(df):
    hl2 = (df["High"] + df["Low"]) / 2
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-df["Close"].shift()).abs(), (df["Low"]-df["Close"].shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(10).mean()
    upper = hl2 + 3 * atr
    lower = hl2 - 3 * atr
    return float(lower.iloc[-1]), float(upper.iloc[-1])

world = world_market()
score = sum((-1 if v > 0.2 else 1 if v < -0.2 else 0) if k in ["Vix","Dollar","Crude"] else (1 if v > 0.1 else -1 if v < -0.1 else 0) for k, v in world.items())

try:
    df = get_data(yahoo_sym, "1m")
    df5 = get_data(yahoo_sym, "5m")
    close = df["Close"]
    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()
    trend5 = 1 if float(df5["Close"].ewm(span=9).mean().iloc[-1]) > float(df5["Close"].ewm(span=21).mean().iloc[-1]) else -1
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
    st_low, st_up = supertrend(df)
    super_up = price > st_low
    swing_high = float(df["High"].iloc[-6:-1].max())
    swing_low = float(df["Low"].iloc[-6:-1].min())
    candle_body = abs(float(df["Close"].iloc[-1]) - float(df["Open"].iloc[-1]))
    big_candle = candle_body > atr * 0.5
    t1 = max(round(atr * 3), 20)
    t2 = max(round(atr * 6), 40)
    if name == "SENSEX":
        t1, t2 = t1 * 3, t2 * 3
    points = score + (2 if price > vw else -2) + (2 if e9 > e21 else -2) + (1 if r >= 54 else -1 if r <= 46 else 0) + (2 if price > swing_high else -2 if price < swing_low else 0) + trend5 + (1 if super_up else -1)

    lock = st.session_state.lock
    if lock and lock["name"] == name:
        signal, color, entry, sl, target1, target2 = lock["signal"], lock["color"], lock["entry"], lock["sl"], lock["target1"], lock["target2"]
        if ("CALL" in signal and price >= target1) or ("PUT" in signal and price <= target1):
            signal, color = "TARGET 1 HIT - EXIT", "#00c853"
        elif ("CALL" in signal and price <= sl) or ("PUT" in signal and price >= sl):
            signal, color = "SL HIT - EXIT", "#616161"
    else:
        if price > swing_high and e9 > e21 and r > 50 and big_candle:
            signal, color, entry, sl = "CONFIRM CALL - ENTRY", "#00c853", price, swing_low
            target1, target2 = entry + t1, entry + t2
            st.session_state.lock = {"name":name,"signal":signal,"color":color,"entry":entry,"sl":sl,"target1":target1,"target2":target2}
            st.session_state.history.append(f"{name} CALL Entry {entry:,.0f} Target1 {target1:,.0f} SL {sl:,.0f}")
        elif price < swing_low and e9 < e21 and r < 50 and big_candle:
            signal, color, entry, sl = "CONFIRM PUT - ENTRY", "#d50000", price, swing_high
            target1, target2 = entry - t1, entry - t2
            st.session_state.lock = {"name":name,"signal":signal,"color":color,"entry":entry,"sl":sl,"target1":target1,"target2":target2}
            st.session_state.history.append(f"{name} PUT Entry {entry:,.0f} Target1 {target1:,.0f} SL {sl:,.0f}")
        elif points >= 1:
            signal, color, entry, sl = "CALL - Taiyaar Raho", "#2e7d32", swing_high, swing_low
            target1, target2 = entry + t1, entry + t2
        elif points <= -1:
            signal, color, entry, sl = "PUT - Taiyaar Raho", "#b71c1c", swing_low, swing_high
            target1, target2 = entry - t1, entry - t2
        else:
            signal, color, entry, sl, target1, target2 = "WAIT", "#f9a825", price, price, price, price

    if "CONFIRM" in signal:
        components.html("<script>new Audio('https://actions.google.com/sounds/v1/alarms/beep_short.ogg').play()</script>", height=0)

    pullback = "Pullback BUY zone EMA21 ke paas" if e9 > e21 and abs(price-e21) < atr else "Pullback SELL zone EMA21 ke paas" if e9 < e21 and abs(price-e21) < atr else "Pullback nahi hai"
    html = f"""
    <div style="background:{color};color:white;text-align:center;padding:16px;border-radius:14px">
      <div style="font-size:32px;font-weight:900">{signal}</div>
      <div style="font-size:16px">Score: {points:+d} | World: {score:+d} | 5Min: {'UP' if trend5==1 else 'DOWN'} | SuperTrend: {'UP' if super_up else 'DOWN'}</div>
    </div>
    <h1 style="text-align:center;margin:8px">{name} {price:,.0f}</h1>
    <p style="text-align:center;font-size:16px">RSI {r:.1f} | EMA9 {e9:,.0f} | EMA21 {e21:,.0f} | VWAP {vw:,.0f}</p>
    <p style="text-align:center">{pullback}</p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
      <div style="background:#263238;color:white;text-align:center;padding:12px;border-radius:12px">ENTRY<div style="font-size:30px;font-weight:900">{entry:,.0f}</div></div>
      <div style="background:#4e342e;color:white;text-align:center;padding:12px;border-radius:12px">SL / EXIT<div style="font-size:30px;font-weight:900">{sl:,.0f}</div></div>
      <div style="background:#1b5e20;color:white;text-align:center;padding:12px;border-radius:12px">TARGET 1<div style="font-size:30px;font-weight:900">{target1:,.0f}</div></div>
      <div style="background:#004d40;color:white;text-align:center;padding:12px;border-radius:12px">TARGET 2<div style="font-size:30px;font-weight:900">{target2:,.0f}</div></div>
    </div>"""
    st.markdown(html, unsafe_allow_html=True)
    st.caption("Last candle: " + str(df.index[-1]))
    st.write("World: " + " | ".join([f"{k} {v:+.2f}%" for k, v in world.items()]))

    oc = option_chain(nse_sym)
    st.subheader("Option Chain")
    if oc:
        st.write(f"Expiry: {oc['expiry']} | PCR: {oc['pcr']:.2f} | Support: {oc['support']:,.0f} | Resistance: {oc['resistance']:,.0f}")
    else:
        st.write("NSE ne abhi Option Chain block kiya hai, thodi der baad refresh karo.")

    st.subheader("FII / DII")
    fd = fii_dii()
    st.write(fd if fd else "FII/DII data abhi nahi aaya, shaam ko update hota hai.")
    st.write("[GIFT NIFTY yahan dekho](https://www.moneycontrol.com/indian-indices/gift-nifty-47.html)")

    st.subheader("Signal History")
    st.write(st.session_state.history if st.session_state.history else "Abhi koi CONFIRM signal nahi aaya")
except Exception as e:
    st.error("Data abhi nahi aa raha. Refresh dabao.")
    st.write(e)

st.subheader("Professional Chart")
tv_html = f"""<div style="height:560px;width:100%"><div id="tv_chart" style="height:100%;width:100%"></div><script src="https://s3.tradingview.com/tv.js"></script><script>new 【entity-TradingView¦canonical_name=TradingView】.widget({{"autosize":true,"symbol":"{tv_sym}","interval":"1","timezone":"Asia/Kolkata","theme":"dark","style":"1","locale":"en","backgroundColor":"#131722","gridColor":"#2a2e39","allow_symbol_change":true,"studies":["STD;EMA","STD;VWAP","STD;RSI"],"container_id":"tv_chart"}});</script></div>"""
components.html(tv_html, height=580)
if st.button("Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
if auto:
    time.sleep(60)
    st.cache_data.clear()
    st.rerun()
