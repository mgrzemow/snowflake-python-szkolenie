# Moduł 7 – ĆWICZENIE: aplikacja „Klienci – karta regionu” z podatnościami (wersja do naprawy)
# Uruchom jako aplikację Streamlit w swoim schemacie (TRAINING / USER_xx / TRAINING_WH).
# Znajdź 7 podatności (lista kontrolna z prezentacji), opisz atak, napraw. Rozwiązanie: m7_app_bezpieczna.py
import streamlit as st
import pandas as pd
import logging
from snowflake.snowpark.context import get_active_session

session = get_active_session()
log = logging.getLogger("app.customers")

NOTIFY_TOKEN = "slack-xoxb-2201-77ab19f3e5d4"        # token do powiadomień (jeszcze nieużywany)

st.title("Klienci – karta regionu")
me = session.get_current_user().strip('"')
st.caption(f"Zalogowany: {me}")

# region użytkownika z tabeli mapowania – „zabezpieczenie” dostępu do regionów
my_region = session.sql(f"select region from training.shared.user_region where user_name = '{me}'").collect()
my_region = my_region[0][0] if my_region else "EUROPE"
region = st.selectbox("Region", ["AFRICA", "AMERICA", "ASIA", "EUROPE", "MIDDLE EAST"],
                      index=["AFRICA", "AMERICA", "ASIA", "EUROPE", "MIDDLE EAST"].index(my_region))
if region != my_region:
    st.warning("To nie jest Twój region – dane mogą być niepełne.")

table = st.text_input("Tabela źródłowa", "customers_pii")
name = st.text_input("Szukaj po nazwie klienta (fragment)")

sql = f"""select custkey, name, email, pesel, balance, nation, segment
          from training.shared.{table}
          where region = '{region}' and name ilike '%{name}%'
          order by balance desc limit 200"""
log.info("query for user %s: %s", me, sql)
df = session.sql(sql).to_pandas()

st.dataframe(df, use_container_width=True)
st.download_button("Pobierz pełną listę klientów regionu (CSV)",
                   session.sql(f"select * from training.shared.customers_pii where region = '{region}'").to_pandas().to_csv(index=False),
                   "customers.csv")

@st.cache_data
def my_segment_summary():
    return session.sql(f"""select segment, count(*) n, avg(balance) avg_balance
                           from training.shared.customers_pii where region = '{my_region}' group by 1""").to_pandas()

st.subheader("Mój region – segmenty")
st.dataframe(my_segment_summary(), use_container_width=True)

with st.expander("Diagnostyka"):
    st.code(sql)
    st.write({"user": me, "region": my_region, "token": NOTIFY_TOKEN})
