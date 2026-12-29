import streamlit as st
import time
from sahiapi import SahiAPI

st.set_page_config(page_title="SAHI Test 3", layout="wide")
st.title("SAHI Live Test")

@st.cache_resource
def connect():
    return SahiAPI.from_credentials(
        key_id=st.secrets["SAHI_KEY_ID"],
        secret=st.secrets["SAHI_SECRET"],
        scopes=[SahiAPI.SCOPE_MARKETDATA_READ]
    )

try:
    api = connect()
    st.success("SAHI CONNECT HO GAYA")
    rows = api.get_instruments()

    nifty = [r for r in rows if str(r.get("company_name", "")).strip().lower() in ["nifty 50", "nifty", "nifty50"]]
    st.subheader("Exact NIFTY")
    for r in nifty:
        st.write(f"id={r.get('id')} | name={r.get('company_name')} | segment={r.get('segment')} | type={r.get('instrument_type')}")
    if not nifty:
        st.write("Exact naam nahi mila, ye wale dekho:")
        for r in rows:
            name = str(r.get("company_name", ""))
            if r.get("instrument_type") == "IDX" and name.lower().startswith("nifty") and len(name) < 12:
                st.write(f"id={r.get('id')} | name={name} | segment={r.get('segment')}")

    ids = {}
    if nifty:
        ids["NIFTY"] = int(nifty[0]["id"])
    ids["SENSEX"] = 736320
    ids["ULTRATECH"] = 11537

    st.subheader("Live Price LTP")
    ltp = api.get_ltp(list(ids.values()))
    st.write(ltp)

    st.subheader("1 Minute Candle Test")
    now_ms = int(time.time() * 1000)
    for label, iid in ids.items():
        data = api.get_candles(iid, "1m", now_ms - 24*60*60*1000, now_ms, include_partial=True)
        candles = data.get("candles", [])
        st.write(label, "candles:", len(candles))
        if candles:
            st.write("Last candle:", candles[-1])

    st.subheader("Option Chain Test")
    for label, iid in ids.items():
        try:
            chain = api.get_option_chain(iid)
            strikes = chain.get("strikes", [])
            st.write(label, "| expiry:", chain.get("expiry"), "| last_price:", chain.get("last_price"), "| strikes:", len(strikes))
            if strikes:
                mid = strikes[len(strikes)//2]
                st.write("Beech wala strike sample:")
                st.write(mid)
        except Exception as e:
            st.write(label, "Option Chain error:", type(e).__name__, str(e))

except Exception as e:
    st.error("Error aaya")
    st.write(type(e).__name__)
    st.write(str(e))
