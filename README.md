# Python w środowisku Snowflake – materiały szkoleniowe

Notatniki (`.ipynb`) i aplikacje Streamlit (`.py`) do dwudniowego szkolenia. Otwórz je w Snowflake:
**Projects → Workspaces → + → From Git repository** (adres tego repozytorium), potem każdy notatnik
uruchamiasz z warehouse `TRAINING_WH` w swoim schemacie `TRAINING.USER_NN`.

| Katalog | Moduł | Pliki |
| --- | --- | --- |
| `m1` | Model wykonania kodu w Snowflake | `m1_model_wykonania` (pokaz), `m1_cwiczenie`, `m1_rozwiazania` |
| `m2a` | Python funkcyjny: podstawy | `m2a_python`, `m2a_cwiczenia`, `m2a_rozwiazania` |
| `m2b` | Python funkcyjny w Snowflake | `m2b_snowflake`, `m2b_cwiczenie`, `m2b_rozwiazanie` |
| `m3` | Serializacja kodu i dekoratory | `m3_serializacja`, `m3_cwiczenie`, `m3_rozwiazania` |
| `m4` | Błędy, logowanie, ponawianie | `m4_bledy`, `m4_cwiczenie`, `m4_rozwiazania` |
| `m5` | Przepływ danych | `m5_przeplyw`, `m5_cwiczenie`, `m5_rozwiazania` |
| `m6` | Streamlit in Snowflake | `m6_streamlit` (notatnik), `m6_demo.py`, `m6_app_v0.py` (ćwiczenie), `m6_app_v1.py` |
| `m7` | Bezpieczeństwo | `m7_bezpieczenstwo`, `m7_app_podatna.py` (ćwiczenie), `m7_app_bezpieczna.py` |
| `admin` | Skrypty trenera (ACCOUNTADMIN) | `setup_training.sql`, `m7_setup_admin.sql` |

Pakiety wymagane w notatnikach spoza domyślnego zestawu: `tenacity` (m3, m4), opcjonalnie `modin` (m5) – dodaj je w panelu **Packages** notatnika.
