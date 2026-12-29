import streamlit as st
from sahiapi import SahiAPI

st.set_page_config(page_title="SAHI Test", layout="wide")
st.title("SAHI Connection Test")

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
    st.write("Access:", list(api.scopes))

    with st.spinner("NIFTY, SENSEX, ULTRATECH dhoondh raha hu..."):
        rows = api.get_instruments()

    def show(title, matches):
        st.subheader(title)
        if matches:
            for r in matches[:10]:
                st.write({
                    "id": r.get("id"),
                    "symbol": r.get("symbol"),
                    "company_name": r.get("company_name"),
                    "segment": r.get("segment"),
                    "instrument_type": r.get("instrument_type"),
                })
        else:
            st.write("Nahi mila")

    show("NIFTY", [r for r in rows if "NIFTY" in str(r.get("company_name", "")).upper() and "BANK" not in str(r.get("company_name", "")).upper()])
    show("SENSEX", [r for r in rows if "SENSEX" in str(r.get("company_name", "")).upper()])
    show("ULTRATECH", [r for r in rows if str(r.get("symbol", "")).upper() == "ULTRACEMCO"])

except Exception as e:
    st.error("SAHI connect nahi hua")
    st.write(type(e).__name__)
    st.write(str(e))
