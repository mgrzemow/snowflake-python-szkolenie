# Moduł 6 – ĆWICZENIE: aplikacja prezentująca wynik potoku (wersja v0 – do optymalizacji)
# Wklej do nowej aplikacji Streamlit w Snowsight: baza TRAINING, Twój schemat USER_xx, warehouse TRAINING_WH.
# Zadanie: doprowadź aplikację do ≤ 1 zapytania na rerun (po rozgrzaniu) bez zmiany tego, co pokazuje.
# W kodzie jest 6 problemów wydajnościowych i 1 sabotaż bezpieczeństwa (cache z danymi zależnymi od użytkownika).
import streamlit as st
import pandas as pd
from snowflake.snowpark.context import get_active_session

session = get_active_session()
session.query_tag = f"app:m6_cw:{session.get_current_user().strip(chr(34)).lower()}"

st.title("Zamówienia – raport dla zespołu BI")

# (1) pełne pobranie przy każdym rerunie
orders = session.sql("""
    select o.o_orderkey, o.o_custkey, o.o_orderstatus, o.o_totalprice, o.o_orderdate,
           n.n_name as nation, r.r_name as region
    from training.shared.orders o
    join training.shared.customers c on c.c_custkey = o.o_custkey
    join training.shared.nation n on n.n_nationkey = c.c_nationkey
    join training.shared.region r on r.r_regionkey = n.n_regionkey
""").to_pandas()

# (2) slider i selectbox bez formularza – rerun na każdy ruch
region = st.selectbox("Region", sorted(orders.REGION.unique()))
min_price = st.slider("Minimalna wartość zamówienia", 0, 500_000, 10_000, step=5_000)
orders["O_ORDERDATE"] = pd.to_datetime(orders.O_ORDERDATE)          # konwersja w pandas – przy każdym rerunie
year = st.selectbox("Rok", sorted(orders.O_ORDERDATE.dt.year.unique()))

# (3) filtrowanie w pandas
f = orders[(orders.REGION == region) & (orders.O_TOTALPRICE >= min_price) & (orders.O_ORDERDATE.dt.year == year)]

col1, col2, col3 = st.columns(3)
col1.metric("Zamówień", f"{len(f):,}")
col2.metric("Suma", f"{f.O_TOTALPRICE.sum():,.0f}")
col3.metric("Średnia", f"{f.O_TOTALPRICE.mean():,.0f}")

st.subheader("Suma per kraj")
st.bar_chart(f.groupby("NATION")["O_TOTALPRICE"].sum())

# (4) zapytanie w pętli: jedno na kraj
st.subheader("Liczba klientów per kraj")
rows = []
for nation in f.NATION.unique():
    n = session.sql(f"""select count(distinct c_custkey) from training.shared.customers c
                        join training.shared.nation n on n.n_nationkey = c.c_nationkey
                        where n.n_name = '{nation}'""").collect()[0][0]
    rows.append({"NATION": nation, "CUSTOMERS": n})
st.dataframe(pd.DataFrame(rows), use_container_width=True)

# (5) sabotaż: cache z danymi zależnymi od użytkownika, użytkownik nie jest w kluczu
@st.cache_data
def my_recent_queries():
    me = session.get_current_user().strip('"')
    return session.sql(f"""select query_text, start_time from table(training.information_schema.query_history_by_user(
                           user_name => '{me}', result_limit => 5))""").to_pandas()

with st.expander("Moje ostatnie zapytania"):
    st.dataframe(my_recent_queries(), use_container_width=True)

# (6) pełna tabela do pobrania – przy każdym rerunie serializowana do CSV
st.download_button("Pobierz wszystkie zamówienia (CSV)", f.to_csv(index=False), "orders.csv")
