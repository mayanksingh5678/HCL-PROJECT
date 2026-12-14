# Demo Video Walkthrough Script (3–4 Minutes)

Use this script when recording your screen demo for the GitHub repository / portfolio submission:

1. **0:00 – 0:30 | Project Goal & Architecture (`README.md`, `docs/problem_statement_and_kpis.md`)**
   - Introduce Project 22 (**Movie Ratings and Box-Office Analysis**) built with **Python + Oracle SQL + Power BI**.
   - Show the Kimball Star Schema (`docs/star_schema_diagram.md`) highlighting `FACT_MOVIE_PERFORMANCE`, `DIM_MOVIE`, `DIM_DATE`, `DIM_GENRE`, and `BRIDGE_MOVIE_GENRE` for many-to-many genres.

2. **0:30 – 1:30 | Python ETL & Data-Quality Test Cases (`scripts/clean_and_transform.py`, `docs/data_quality_report.md`)**
   - Show the 1:1 merge of `tmdb_5000_movies.csv` and `tmdb_5000_credits.csv` (4,803 titles).
   - Highlight how key test cases were caught and flagged:
     - **1,037** missing budgets (`budget = 0`)
     - **1,427** zero revenues (`revenue = 0`)
     - **44** unit-scale anomalies (`0 < amount < $1,000`, e.g., `budget = 10`)
     - **3,875** multi-genre movies normalized via `BRIDGE_MOVIE_GENRE`.
   - Run `pytest` in terminal to show automated verification & manual 3-genre match (`Action`, `Comedy`, `Drama`).

3. **1:30 – 2:20 | Oracle SQL Model & Views (`sql/01_ddl.sql` – `sql/04_views.sql`)**
   - Walk through the Oracle DDL constraints, SQL*Loader control files (`sql/ctl/*.ctl`), genre aggregation queries (`MEDIAN()`, `CORR()`, `DENSE_RANK()`), and reporting views (`VW_GENRE_PERFORMANCE`, `VW_TOP10_PROFIT_MOVIES`).
   - Run `python scripts/verify_sql_sqlite.py` to demonstrate exact reconciliation across all 21 genres, 90 years, and Top 10 profit leaders.

4. **2:20 – 3:30 | Interactive Dashboard & Power BI Assets (`dashboard/index.html`, `powerbi/`)**
   - Open `dashboard/index.html` in the browser (and show `powerbi/DAX_Measures.dax` + `.pbip`).
   - Click **Adventure** / **Horror** in the Genre bar chart to show live cross-filtering across KPI cards, the yearly trend chart, the Top 10 Profit leaderboard, and the Movie Explorer table.
   - Toggle **Full-Credit Attribution** vs **Primary Genre Only** and **Verified Financials Only** to demonstrate transparent financial governance.
