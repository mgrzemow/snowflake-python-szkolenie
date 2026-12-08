# Moduł 6 – aplikacja demonstracyjna trenera: licznik rerunów i zapytań
# Wklej do nowej aplikacji Streamlit w Snowsight (baza TRAINING, schemat TRAINER, warehouse TRAINING_WH).
import streamlit as st
import pandas as pd
from snowflake.snowpark.context import get_active_session
from snowflake.snowpark.functions import col, sum as sum_, count

session = get_active_session()
session.query_tag = "app:m6_demo"

# --- licznik rerunów: session_state przeżywa rerun, zmienna lokalna nie ---
st.session_state.runs = st.session_state.get("runs", 0) + 1
local_counter = 0
local_counter += 1

st.title("Moduł 6 – model wykonania")
st.sidebar.metric("Rerun #", st.session_state.runs)
st.sidebar.caption(f"zmienna lokalna: {local_counter} (zawsze 1)")

mode = st.sidebar.radio("Tryb pobierania", ["A: wszystko do pandas", "B: agregacja na serwerze", "C: B + cache_data(ttl)"])

ORDERS = "training.shared.orders"

def load_all() -> pd.DataFrame:
    return session.table(ORDERS).select("O_ORDERPRIORITY", "O_ORDERSTATUS", "O_TOTALPRICE").limit(300_000).to_pandas()

def load_agg(status: str) -> pd.DataFrame:
    return (session.table(ORDERS).filter(col("O_ORDERSTATUS") == status)
            .group_by("O_ORDERPRIORITY").agg(count("*").alias("N"), sum_("O_TOTALPRICE").alias("TOTAL"))
            .sort("O_ORDERPRIORITY").to_pandas())

@st.cache_data(ttl=300)
def load_agg_cached(status: str) -> pd.DataFrame:
    return load_agg(status)

# --- widżety: bez formularza każdy ruch = rerun ---
status = st.selectbox("Status zamówienia", ["F", "O", "P"])
threshold = st.slider("Próg (tylko generuje reruny)", 0, 100, 50)

qh = session.query_history()
with qh:
    if mode.startswith("A"):
        pdf = load_all()
        out = pdf[pdf.O_ORDERSTATUS == status].groupby("O_ORDERPRIORITY").agg(N=("O_TOTALPRICE", "size"), TOTAL=("O_TOTALPRICE", "sum")).reset_index()
    elif mode.startswith("B"):
        out = load_agg(status)
    else:
        out = load_agg_cached(status)

st.sidebar.metric("Zapytań w tym rerunie", len(qh.queries))
st.dataframe(out, use_container_width=True)
st.caption("Zmień slider kilka razy i patrz na liczniki. Potem w notebooku m6_streamlit: zapytania po query_tag = 'app:m6_demo'.")
