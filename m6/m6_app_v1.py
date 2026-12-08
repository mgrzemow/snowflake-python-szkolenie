# Moduł 6 – ROZWIĄZANIE: ta sama aplikacja po optymalizacji (≤ 1 zapytanie na rerun po rozgrzaniu)
import streamlit as st
import pandas as pd
from snowflake.snowpark.context import get_active_session
from snowflake.snowpark.functions import col, sum as sum_, count, avg, year, count_distinct

session = get_active_session()
ME = session.get_current_user().strip('"')
session.query_tag = f"app:m6_cw:{ME.lower()}"

st.title("Zamówienia – raport dla zespołu BI")

_o = session.table("training.shared.orders"); _c = session.table("training.shared.customers")
_n = session.table("training.shared.nation"); _r = session.table("training.shared.region")
ORDERS = (_o.join(_c, _o["o_custkey"] == _c["c_custkey"])
            .join(_n, _c["c_nationkey"] == _n["n_nationkey"])
            .join(_r, _n["n_regionkey"] == _r["r_regionkey"])
            .select(_o["o_orderkey"].alias("O_ORDERKEY"), _o["o_totalprice"].alias("O_TOTALPRICE"),
                    _o["o_orderdate"].alias("O_ORDERDATE"), _c["c_custkey"].alias("C_CUSTKEY"),
                    _n["n_name"].alias("NATION"), _r["r_name"].alias("REGION")))

# listy do widżetów: małe, rzadko zmienne → cache z długim ttl, jedno zapytanie na 1 h dla wszystkich
@st.cache_data(ttl=3600)
def dimensions() -> tuple[list, list]:
    regions = [r[0] for r in session.table("training.shared.region").select("r_name").sort("r_name").collect()]
    years = [r[0] for r in session.table("training.shared.orders").select(year("o_orderdate").alias("y")).distinct().sort("y").collect()]
    return regions, years

# (1)+(3)+(4): JEDNO zapytanie – agregacja per kraj na serwerze; metryki policzone z agregatu
@st.cache_data(ttl=600)
def summary(region: str, min_price: int, yr: int) -> pd.DataFrame:
    return (ORDERS.filter((col("REGION") == region) & (col("O_TOTALPRICE") >= min_price) & (year(col("O_ORDERDATE")) == yr))
            .group_by("NATION")
            .agg(count("*").alias("ORDERS"), sum_("O_TOTALPRICE").alias("TOTAL"), count_distinct("C_CUSTKEY").alias("CUSTOMERS"))
            .sort("NATION").to_pandas())

# (5): użytkownik jest argumentem → osobny wpis cache per osoba (a ttl krótki, bo to „moje ostatnie”)
@st.cache_data(ttl=60)
def recent_queries(user: str) -> pd.DataFrame:
    return session.sql("""select query_text, start_time from table(training.information_schema.query_history_by_user(
                          user_name => ?, result_limit => 5))""", params=[user]).to_pandas()

regions, years = dimensions()

# (2): formularz – trzy widżety, jeden rerun
with st.form("filters"):
    region = st.selectbox("Region", regions)
    min_price = st.slider("Minimalna wartość zamówienia", 0, 500_000, 10_000, step=5_000)
    yr = st.selectbox("Rok", years, index=len(years) - 1)
    st.form_submit_button("Pokaż")

agg = summary(region, min_price, yr)

c1, c2, c3 = st.columns(3)
n_orders = int(agg.ORDERS.sum()); total = float(agg.TOTAL.sum())
c1.metric("Zamówień", f"{n_orders:,}")
c2.metric("Suma", f"{total:,.0f}")
c3.metric("Średnia", f"{(total / n_orders if n_orders else 0):,.0f}")

st.subheader("Suma per kraj")
st.bar_chart(agg.set_index("NATION")["TOTAL"])
st.subheader("Liczba klientów per kraj (z zamówieniami w filtrze)")
st.dataframe(agg[["NATION", "CUSTOMERS"]], use_container_width=True)

with st.expander("Moje ostatnie zapytania"):
    st.dataframe(recent_queries(ME), use_container_width=True)

# (6): eksport dopiero na życzenie i tylko agregatu; pełny eksport to zadanie dla potoku, nie dla aplikacji
if st.button("Przygotuj CSV z agregatem"):
    st.download_button("Pobierz", agg.to_csv(index=False), f"orders_{region}_{yr}.csv")

st.caption(f"rerun #{st.session_state.setdefault('runs', 0)}"); st.session_state.runs += 1
