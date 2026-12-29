import streamlit as st
from sahiapi import SahiAPI
from collections import Counter

st.set_page_config(page_title="SAHI Test 2", layout="wide")
st.title("SAHI Index Test")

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

    st.subheader("Instrument Types")
    st.write(Counter([str(r.get("instrument_type")) for r in rows]).most_common(20))

    def show(title, matches):
        st.subheader(title)
        for r in matches[:15]:
            st.write({
                "id": r.get("id"),
                "symbol": r.get("symbol"),
                "company_name": r.get("company_name"),
                "segment": r.get("segment"),
                "instrument_type": r.get("instrument_type"),
            })
        if not matches:
            st.write("Nahi mila")

    show("NIFTY Index", [
        r for r in rows
        if "NIFTY" in str(r.get("company_name", "")).upper()
        and str(r.get("instrument_type", "")).upper() not in ["ETF", "STK", "CE", "PE", "FUT"]
    ])
    show("SENSEX Index", [
        r for r in rows
        if "SENSEX" in str(r.get("company_name", "")).upper()
        and str(r.get("instrument_type", "")).upper() not in ["ETF", "STK", "CE", "PE", "FUT"]
    ])
    show("Symbol NIFTY / SENSEX", [
        r for r in rows
        if str(r.get("symbol", "")).upper() in ["NIFTY", "SENSEX", "NIFTY 50", "BSE SENSEX"]
    ])

except Exception as e:
    st.error("Error aaya")
    st.write(type(e).__name__)
    st.write(str(e))
