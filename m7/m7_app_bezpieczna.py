# Moduł 7 – ROZWIĄZANIE: ta sama aplikacja po usunięciu 7 podatności (numeracja w komentarzach)
#
# 1. SQL injection w wartości: f-string z `name` i `region`            → params / DataFrame API
# 2. SQL injection w identyfikatorze: `table` z text_input              → allow-list (słownik)
# 3. Sekret w kodzie (NOTIFY_TOKEN) + wyświetlany w „Diagnostyce”       → obiekt SECRET, nic w kodzie
# 4. Cache z danymi zależnymi od użytkownika bez użytkownika w kluczu   → użytkownik jako argument
# 5. Ograniczenie regionu w UI (selectbox + warning), nie przy danych   → tabela z row access policy; UI tylko pokazuje
# 6. PII w logach (pełny SQL z nazwą klienta) i w „Diagnostyce”         → log identyfikatorów; bez echa SQL
# 7. Eksport pełnej tabeli PII                                           → eksport agregatu; maskowanie i tak działa
# + query_tag, żeby audyt widział aplikację
import streamlit as st
import pandas as pd
import logging
from snowflake.snowpark.context import get_active_session
from snowflake.snowpark.functions import col, count, avg, lower, lit

session = get_active_session()
ME = session.get_current_user().strip('"')
session.query_tag = f"app:m7_customers:{ME.lower()}"
log = logging.getLogger("app.customers")

# (2) allow-list: etykieta → nazwa obiektu; input użytkownika nigdy nie jest identyfikatorem
SOURCES = {"Klienci (PII, maskowane)": "training.shared.customers_pii",
           "Zamówienia (polityka wierszy)": "training.shared.orders_rls"}

st.title("Klienci – karta regionu")
st.caption(f"Zalogowany: {ME}")

# (5) region nie jest zabezpieczeniem – to tylko filtr prezentacyjny; dane, których użytkownik
#     nie może widzieć, odcina polityka wierszy na tabeli (orders_rls) / maskowanie (customers_pii)
regions = [r[0] for r in session.table("training.shared.region").select("r_name").sort("r_name").collect()]
region = st.selectbox("Region", regions)
source = st.selectbox("Źródło", list(SOURCES))
name = st.text_input("Szukaj po nazwie klienta (fragment)")

# (1) wartości jako parametry / literały DataFrame API – nigdy sklejane
if SOURCES[source].endswith("customers_pii"):
    df = (session.table(SOURCES[source])
          .filter((col("region") == region) & lower(col("name")).like(lit(f"%{name.lower()}%")))   # lit() = literał, nie SQL
          .select("custkey", "name", "email", "pesel", "balance", "nation", "segment")
          .sort(col("balance").desc()).limit(200).to_pandas())
else:
    df = session.sql("""select o_orderkey, o_custkey, o_totalprice, o_orderdate, region
                        from training.shared.orders_rls where region = ? order by o_totalprice desc limit 200""",
                     params=[region]).to_pandas()

# (6) log: kto, co, ile – bez treści zapytania i bez danych
log.info("search user=%s source=%s region=%s rows=%d", ME, SOURCES[source], region, len(df))
st.dataframe(df, use_container_width=True)

# (4) użytkownik w kluczu cache → każdy ma swój wpis; ttl, bo dane się zmieniają
@st.cache_data(ttl=300)
def segment_summary(user: str, region: str) -> pd.DataFrame:
    return (session.table("training.shared.customers_pii").filter(col("region") == region)
            .group_by("segment").agg(count("*").alias("N"), avg("balance").alias("AVG_BALANCE")).to_pandas())

st.subheader("Segmenty w regionie")
summary = segment_summary(ME, region)
st.dataframe(summary, use_container_width=True)

# (7) eksport: agregat, świadomy klik, zalogowany
if st.button("Przygotuj eksport agregatu"):
    log.info("export user=%s region=%s rows=%d", ME, region, len(summary))
    st.download_button("Pobierz CSV", summary.to_csv(index=False), f"segments_{region}.csv")

# (3) brak sekretu w kodzie; powiadomienia robi procedura z SECRET + EAI:
#     session.call("notify.send", f"export by {ME}")   – procedura ma SECRETS=(…), aplikacja nie zna tokenu
with st.expander("Diagnostyka"):
    st.write({"user": ME, "region": region, "rows": len(df)})
