import streamlit as st

st.set_page_config(page_title="NIFTY AI PRO", layout="wide")
st.title("📈 NIFTY AI PRO")

symbol = st.selectbox("Select Karo", ["NIFTY 50", "SENSEX", "ULTRATECH"])

st.info("Abhi ye test version hai. Live data SAHI login ke baad aayega.")

if symbol == "NIFTY 50":
    st.metric("NIFTY 50", "WAIT", "1 Minute Signal")
    st.write("Support: 25,000 | Resistance: 26,000")
elif symbol == "SENSEX":
    st.metric("SENSEX", "WAIT", "1 Minute Signal")
    st.write("Support / Resistance live data ke baad aayega")
else:
    st.metric("ULTRATECH", "WAIT", "5 Minute Signal - Sirf ATM")
    st.write("Monthly Expiry | Sirf ATM Strike lena hai")

st.subheader("Smart Decision Engine")
st.warning("WAIT — Confirmation abhi nahi mila")
st.write("Signal flow: WAIT -> CALL / PUT -> CONFIRM -> ENTRY -> EXIT")
st.write("Entry: WAIT | SL: WAIT | Target 1: WAIT points | Target 2: WAIT points")

if st.button("🔄 Refresh Karo"):
    st.rerun()
