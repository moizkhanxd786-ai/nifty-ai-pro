import streamlit as st
import pandas as pd
import streamlit.components.v1 as components
import time, requests
import xml.etree.ElementTree as ET
from sahiapi import SahiAPI
import yfinance as yf
import plotly.graph_objects as go

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.markdown("<h2 style='text-align:center'>NIFTY AI PRO</h2>", unsafe_allow_html=True)

SYMBOLS = {
    "NIFTY 50": {"id": 10854, "step": 50},
    "SENSEX": {"id": 736320, "step": 100},
    "ULTRATECH": {"id": 11537, "step": 20},
}
name = st.selectbox("Select Karo", list(SYMBOLS.keys()))
auto = st.checkbox("Auto Refresh har 60 second", value=True)
info = SYMBOLS[name]
iid = info["id"]

if "lock" not in st.session_state:
    st.session_state.lock = None
if "history" not in st.session_state:
    st.session_state.history = []
if st.button("Signal Lock Reset Karo"):
    st.session_state.lock = None

@st.cache_resource
def connect():
    return SahiAPI.from_credentials(
        key_id=st.secrets["SAHI_KEY_ID"],
        secret=st.secrets["SAHI_SECRET"],
        scopes=[SahiAPI.SCOPE_MARKETDATA_READ]
    )

def candles(api, instrument_id, size):
    now_ms = int(time.time() * 1000)
    data = api.get_candles(instrument_id, size, now_ms - 4*24*60*60*1000, now_ms, include_partial=True)
    rows = data.get("candles", [])
    df = pd.DataFrame(rows, columns=["ts", "Open", "High", "Low", "Close", "Volume"])
    df["time"] = pd.to_datetime(df["ts"], unit="ms", utc=True).dt.tz_convert("Asia/Kolkata")
    for c in ["Open", "High", "Low", "Close"]:
        df[c] = df[c] / 100
    today = df["time"].dt.date.max()
    return df[df["time"].dt.date == today].reset_index(drop=True)

def supertrend(df):
    hl2 = (df["High"] + df["Low"]) / 2
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-df["Close"].shift()).abs(), (df["Low"]-df["Close"].shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1/10, adjust=False).mean()
    upper = hl2 + 3 * atr
    lower = hl2 - 3 * atr
    trend = [1]
    for i in range(1, len(df)):
        if df["Close"].iloc[i] > upper.iloc[i-1]:
            trend.append(1)
        elif df["Close"].iloc[i] < lower.iloc[i-1]:
            trend.append(-1)
        else:
            trend.append(trend[-1])
    return trend[-1]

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
        except Exception:
            result[label] = 0
    return result

@st.cache_data(ttl=900)
def fii_dii():
    try:
        h = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
        s = requests.Session()
        s.get("https://www.nseindia.com", headers=h, timeout=5)
        data = s.get("https://www.nseindia.com/api/fiidiiTradeReact", headers=h, timeout=5).json()
        return [(x.get("category"), float(x.get("netValue", 0))) for x in data]
    except Exception:
        return []

@st.cache_data(ttl=60)
def world_news_score():
    positive = ["rally", "surge", "gain", "gains", "jump", "soar", "record high", "bullish", "rate cut", "ceasefire", "peace deal", "trade deal", "strong growth", "recovery", "boost", "all-time high", "inflation cools", "inflation falls"]
    negative = ["crash", "plunge", "selloff", "sell-off", "bearish", "rate hike", "war", "attack", "missile", "recession", "slump", "tumble", "crisis", "tariff", "sanction", "inflation rises", "inflation surges", "bank collapse", "default"]
    big_negative = ["war", "attack", "missile", "crash", "bank collapse", "tariff"]
    big_positive = ["ceasefire", "peace deal", "trade deal", "rate cut"]
    queries = [
        "NIFTY SENSEX stock market India",
        "US stock market Dow 【entity-Nasdaq¦canonical_name=Nasdaq】 Fed",
        "Europe stock market FTSE 【entity-DAX¦canonical_name=DAX】",
        "Asia market 【entity-Nikkei¦canonical_name=Nikkei】 Hang Seng China",
        "crude oil gold dollar rupee",
        "war tariff 【entity-Trump¦canonical_name=Trump】 China trade",
        "RBI inflation India economy",
    ]
    total = 0
    seen = set()
    for q in queries:
        try:
            url = "https://news.google.com/rss/search?q=" + requests.utils.quote(q) + "&hl=en-IN&gl=IN&ceid=IN:en"
            res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=8)
            root = ET.fromstring(res.content)
            for item in root.findall(".//item")[:6]:
                title = (item.findtext("title") or "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)
                low = title.lower()
                total += sum(1 for w in positive if w in low)
                total -= sum(1 for w in negative if w in low)
                total -= 2 * sum(1 for w in big_negative if w in low)
                total += 2 * sum(1 for w in big_positive if w in low)
        except Exception:
            pass
    if total >= 6:
        return 2
    if total >= 3:
        return 1
    if total <= -6:
        return -2
    if total <= -3:
        return -1
    return 0

world = world_market()
world_score = sum((-1 if v > 0.2 else 1 if v < -0.2 else 0) if k in ["Vix", "Dollar", "Crude"] else (1 if v > 0.1 else -1 if v < -0.1 else 0) for k, v in world.items())
news_score = world_news_score()

try:
    api = connect()
    df = candles(api, iid, "1m")
    df5 = candles(api, iid, "5m")
    ltp_data = api.get_ltp(iid)["data"][str(iid)]
    price = float(ltp_data["last_trade_price"]) / 100
    last_time = df["time"].iloc[-1]
    market_open_for_entry = (last_time.hour * 60 + last_time.minute) < (15 * 60 + 10)

    close = df["Close"]
    ema9 = close.ewm(span=9).mean()
    ema21 = close.ewm(span=21).mean()
    df["EMA9"] = ema9
    df["EMA21"] = ema21
    trend5 = 1 if float(df5["Close"].ewm(span=9).mean().iloc[-1]) > float(df5["Close"].ewm(span=21).mean().iloc[-1]) else -1
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = -delta.clip(upper=0).ewm(alpha=1/14, adjust=False).mean()
    rsi = 100 - (100 / (1 + gain / loss))
    typical = (df["High"] + df["Low"] + df["Close"]) / 3
    vol = df["Volume"].astype(float)
    if len(vol) > 20 and vol.is_monotonic_increasing:
        vol = vol.diff().fillna(vol.iloc[0]).clip(lower=0)
    vwap = (typical * vol).cumsum() / vol.cumsum() if vol.sum() > 0 else typical.expanding().mean()
    df["VWAP"] = vwap
    tr = pd.concat([df["High"]-df["Low"], (df["High"]-close.shift()).abs(), (df["Low"]-close.shift()).abs()], axis=1).max(axis=1)
    atr = float(tr.rolling(14).mean().iloc[-1])
    r = float(rsi.iloc[-1])
    e9, e21, vw = float(ema9.iloc[-1]), float(ema21.iloc[-1]), float(vwap.iloc[-1])
    st_trend = supertrend(df)
    swing_high = float(df["High"].iloc[-6:-1].max())
    swing_low = float(df["Low"].iloc[-6:-1].min())
    candle_body = abs(float(df["Close"].iloc[-1]) - float(df["Open"].iloc[-1]))
    big_candle = candle_body > atr * 0.5
    not_extended = abs(price - e21) < atr * 4
    scale = 3 if name == "SENSEX" else 0.15 if name == "ULTRATECH" else 1
    t1 = max(round(atr * 3), round(20 * scale))
    t2 = max(round(atr * 6), round(40 * scale))

    chain = api.get_option_chain(iid)
    strikes = chain.get("strikes", [])
    near = [s for s in strikes if abs(s["strike"] / 100 - price) <= info["step"] * 10] or strikes
    ce_oi = sum((s.get("ce") or {}).get("open_interest", 0) or 0 for s in near)
    pe_oi = sum((s.get("pe") or {}).get("open_interest", 0) or 0 for s in near)
    pcr = pe_oi / ce_oi if ce_oi else 0
    res_row = max(near, key=lambda s: (s.get("ce") or {}).get("open_interest", 0) or 0)
    sup_row = max(near, key=lambda s: (s.get("pe") or {}).get("open_interest", 0) or 0)
    resistance = res_row["strike"] / 100
    support = sup_row["strike"] / 100
    atm_row = min(strikes, key=lambda s: abs(s["strike"] / 100 - price))
    atm = atm_row["strike"] / 100
    ce = atm_row.get("ce") or {}
    pe = atm_row.get("pe") or {}
    oc_score = 1 if pcr > 1.1 else -1 if pcr < 0.8 else 0

    points = world_score + news_score + oc_score + (2 if price > vw else -2) + (2 if e9 > e21 else -2) + (1 if r >= 54 else -1 if r <= 46 else 0) + (2 if price > swing_high else -2 if price < swing_low else 0) + trend5 + st_trend

    lock = st.session_state.lock
    if lock and lock["name"] == name:
        signal, color, entry, sl, target1, target2 = lock["signal"], lock["color"], lock["entry"], lock["sl"], lock["target1"], lock["target2"]
        if ("CALL" in signal and price >= target1) or ("PUT" in signal and price <= target1):
            signal, color = "TARGET 1 HIT - EXIT", "#00c853"
        elif ("CALL" in signal and price <= sl) or ("PUT" in signal and price >= sl):
            signal, color = "SL HIT - EXIT", "#616161"
    else:
        if market_open_for_entry and news_score > -2 and not_extended and points >= 3 and price > swing_high and e9 > e21 and 50 < r < 72 and big_candle:
            signal, color, entry = "CONFIRM CALL - ENTRY", "#00c853", price
            sl = max(swing_low, entry - t1)
            target1, target2 = entry + t1, entry + t2
            st.session_state.lock = {"name": name, "signal": signal, "color": color, "entry": entry, "sl": sl, "target1": target1, "target2": target2}
            st.session_state.history.append(f"{name} CALL Entry {entry:,.0f} Target1 {target1:,.0f} SL {sl:,.0f}")
        elif market_open_for_entry and news_score < 2 and not_extended and points <= -3 and price < swing_low and e9 < e21 and 28 < r < 50 and big_candle:
            signal, color, entry = "CONFIRM PUT - ENTRY", "#d50000", price
            sl = min(swing_high, entry + t1)
            target1, target2 = entry - t1, entry - t2
            st.session_state.lock = {"name": name, "signal": signal, "color": color, "entry": entry, "sl": sl, "target1": target1, "target2": target2}
            st.session_state.history.append(f"{name} PUT Entry {entry:,.0f} Target1 {target1:,.0f} SL {sl:,.0f}")
        elif not market_open_for_entry:
            signal, color, entry, sl, target1, target2 = "WAIT - Market Band Hone Wala Hai", "#616161", None, None, None, None
        elif points >= 3:
            signal, color, entry, sl = "CALL - Taiyaar Raho", "#2e7d32", swing_high, max(swing_low, swing_high - t1)
            target1, target2 = entry + t1, entry + t2
        elif points <= -3:
            signal, color, entry, sl = "PUT - Taiyaar Raho", "#b71c1c", swing_low, min(swing_high, swing_low + t1)
            target1, target2 = entry - t1, entry - t2
        else:
            signal, color, entry, sl, target1, target2 = "WAIT - No Trade Zone", "#f9a825", None, None, None, None

    if "CONFIRM" in signal:
        components.html("<script>new Audio('https://actions.google.com/sounds/v1/alarms/beep_short.ogg').play()</script>", height=0)

    def fmt(x):
        return "--" if x is None else f"{x:,.0f}"

    pullback = "Pullback BUY zone EMA21 ke paas" if e9 > e21 and abs(price - e21) < atr else "Pullback SELL zone EMA21 ke paas" if e9 < e21 and abs(price - e21) < atr else "Pullback nahi hai"
    html = f"""
    <div style="background:{color};color:white;text-align:center;padding:16px;border-radius:14px">
      <div style="font-size:32px;font-weight:900">{signal}</div>
      <div style="font-size:16px">Score: {points:+d} | World: {world_score:+d} | News: {news_score:+d} | 5Min: {'UP' if trend5 == 1 else 'DOWN'} | SuperTrend: {'UP' if st_trend == 1 else 'DOWN'} | SAHI LIVE</div>
    </div>
    <h1 style="text-align:center;margin:8px">{name} {price:,.2f}</h1>
    <p style="text-align:center;font-size:16px">RSI {r:.1f} | EMA9 {e9:,.0f} | EMA21 {e21:,.0f} | VWAP {vw:,.0f}</p>
    <p style="text-align:center">{pullback}</p>
    <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px">
      <div style="background:#263238;color:white;text-align:center;padding:12px;border-radius:12px">ENTRY<div style="font-size:30px;font-weight:900">{fmt(entry)}</div></div>
      <div style="background:#4e342e;color:white;text-align:center;padding:12px;border-radius:12px">SL / EXIT<div style="font-size:30px;font-weight:900">{fmt(sl)}</div></div>
      <div style="background:#1b5e20;color:white;text-align:center;padding:12px;border-radius:12px">TARGET 1<div style="font-size:30px;font-weight:900">{fmt(target1)}</div></div>
      <div style="background:#004d40;color:white;text-align:center;padding:12px;border-radius:12px">TARGET 2<div style="font-size:30px;font-weight:900">{fmt(target2)}</div></div>
    </div>"""
    st.markdown(html, unsafe_allow_html=True)
    st.caption("Last candle: " + str(last_time))
    st.write("World: " + " | ".join([f"{k} {v:+.2f}%" for k, v in world.items()]))

    st.subheader("Live Chart - SAHI Candle")
    chart_df = df.tail(120)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=chart_df["time"], open=chart_df["Open"], high=chart_df["High"], low=chart_df["Low"], close=chart_df["Close"], name="Price"))
    fig.add_trace(go.Scatter(x=chart_df["time"], y=chart_df["EMA9"], name="EMA9", line=dict(color="orange", width=1)))
    fig.add_trace(go.Scatter(x=chart_df["time"], y=chart_df["EMA21"], name="EMA21", line=dict(color="cyan", width=1)))
    fig.add_trace(go.Scatter(x=chart_df["time"], y=chart_df["VWAP"], name="VWAP", line=dict(color="magenta", width=1)))
    if abs(support - price) <= info["step"] * 6:
        fig.add_hline(y=support, line_color="green", annotation_text=f"Support {support:,.0f}")
    if abs(resistance - price) <= info["step"] * 6:
        fig.add_hline(y=resistance, line_color="red", annotation_text=f"Resistance {resistance:,.0f}")
    y_min = float(chart_df["Low"].min()) - atr * 2
    y_max = float(chart_df["High"].max()) + atr * 2
    fig.update_layout(height=520, template="plotly_dark", xaxis_rangeslider_visible=False, dragmode=False, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h"))
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True, side="right", range=[y_min, y_max])
    st.plotly_chart(fig, use_container_width=True, config={"scrollZoom": False, "displayModeBar": False})

    st.subheader("Option Chain - SAHI Live")
    st.write(f"Expiry: **{chain.get('expiry')}** | PCR: **{pcr:.2f}** | Support: **{support:,.0f}** | Resistance: **{resistance:,.0f}**")
    st.write(f"ATM Strike: **{atm:,.0f}**")
    col1, col2 = st.columns(2)
    with col1:
        g = ce.get("greeks") or {}
        st.success(f"CE Premium: {(ce.get('last_trade_price') or 0)/100:,.2f}")
        st.write(f"Delta: {g.get('delta', 0):.2f} | Theta: {g.get('theta', 0):.2f}")
        st.write(f"OI: {ce.get('open_interest', 0):,} | Volume: {ce.get('volume_today', 0):,}")
    with col2:
        g = pe.get("greeks") or {}
        st.error(f"PE Premium: {(pe.get('last_trade_price') or 0)/100:,.2f}")
        st.write(f"Delta: {g.get('delta', 0):.2f} | Theta: {g.get('theta', 0):.2f}")
        st.write(f"OI: {pe.get('open_interest', 0):,} | Volume: {pe.get('volume_today', 0):,}")

    st.subheader("Zero Hero Scanner")
    zh = []
    for s in strikes:
        strike = s["strike"] / 100
        for side in ["ce", "pe"]:
            leg = s.get(side) or {}
            prem = (leg.get("last_trade_price") or 0) / 100
            dlt = abs((leg.get("greeks") or {}).get("delta", 0))
            otm = (side == "ce" and strike > price) or (side == "pe" and strike < price)
            if otm and 3 <= prem <= 30 and 0.05 <= dlt <= 0.35 and abs(strike - price) <= info["step"] * 6:
                zh.append((prem, strike, side.upper(), (leg.get("greeks") or {}).get("delta", 0)))
    zh = sorted(zh)[:6]
    if zh:
        for prem, strike, side, dlt in zh:
            st.write(f"**{strike:,.0f} {side}** | Premium: {prem:,.2f} | Delta: {dlt:.2f}")
    else:
        st.write("Abhi sahi Zero Hero option nahi hai")

    st.subheader("FII / DII")
    fd = fii_dii()
    if fd:
        for cat, val in fd:
            bg = "#1b5e20" if val >= 0 else "#b71c1c"
            st.markdown(f"<div style='background:{bg};color:white;text-align:center;padding:10px;border-radius:10px;margin:4px'><b>{cat}</b><div style='font-size:26px;font-weight:900'>{val:+,.2f} crore</div></div>", unsafe_allow_html=True)
    else:
        st.write("FII/DII data abhi nahi aaya, shaam ko update hota hai.")
    st.write("[GIFT NIFTY yahan dekho](https://www.moneycontrol.com/indian-indices/gift-nifty-47.html)")

    st.subheader("Signal History")
    if st.session_state.history:
        for h in st.session_state.history:
            st.write(h)
    else:
        st.write("Abhi koi CONFIRM signal nahi aaya")

except Exception as e:
    st.error("SAHI data abhi nahi aa raha. Key aaj approve hai ya nahi, SAHI API Dashboard me check karo.")
    st.write(type(e).__name__)
    st.write(str(e))

if st.button("Refresh Karo"):
    st.cache_data.clear()
    st.rerun()
if auto:
    time.sleep(60)
    st.rerun()
