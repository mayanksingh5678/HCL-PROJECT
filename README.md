# Movie Ratings and Box-Office Analysis (Project 22)

An end-to-end **Python + Oracle SQL + Power BI** analytics project analyzing ratings, budgets, box-office revenues, net profit, and ROI across **4,803 movies** from the **TMDB 5000 Movie Dataset**.

---

## Project Architecture & Tech Stack
- **Python (`pandas`, `matplotlib`, `seaborn`, `nbformat`, `pytest`)**: Merges `tmdb_5000_movies.csv` and `tmdb_5000_credits.csv`, parses nested JSON (`genres`, `cast`, `crew`, `production_countries`, `production_companies`), flags financial & rating edge cases, builds a Kimball Star Schema, and reconciles 3 benchmark genres directly against raw JSON.
- **Oracle SQL (`sql/` + SQLite Verification)**: Production Oracle DDL (`01_ddl.sql`), SQL*Loader control files (`sql/ctl/*.ctl` + `02_load_data.sql`), analytical queries (`03_analysis_queries.sql` using `DENSE_RANK()`, `MEDIAN()`, `CORR()`, rolling window averages), and reporting views (`04_views.sql`). All 21 genres, 90 release years, and Top 10 profit rankings are verified locally via SQLite (`scripts/verify_sql_sqlite.py`).
- **Power BI & Interactive Dashboard (`powerbi/`, `dashboard/index.html`)**:
  - Power BI Project scaffold (`.pbip` + TMDL/Report structure), full DAX measure library (`powerbi/DAX_Measures.dax`), and step-by-step `.pbix` guide (`powerbi/POWERBI_BUILD_GUIDE.md`).
  - Self-contained **Interactive HTML Dashboard** ([dashboard/index.html](dashboard/index.html)) with live Genre, Decade, Attribution-Mode, Financial-Quality, and Vote-Count slicers, 5 KPI cards, drill-down charts, and searchable movie explorer.

---

## Repository Structure
```text
├── data/
│   ├── raw/                        # tmdb_5000_movies.csv & tmdb_5000_credits.csv
│   └── processed/                  # Star schema CSVs, DQ summary, verification tables
├── docs/
│   ├── charts/                     # Generated EDA charts (PNG)
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.md      # Mermaid ER / Star-Schema diagram
│   ├── data_quality_report.md      # Missing budget, zero revenue, multi-genre audit
│   ├── insights_summary.md         # Executive findings & Top 10 profit table
│   └── demo_video_script.md        # Screen-recording walkthrough script
├── notebooks/
│   └── movie_analysis_eda.ipynb    # Interactive EDA notebook
├── powerbi/
│   ├── MovieRatingsBoxOffice.pbip
│   ├── DAX_Measures.dax
│   └── POWERBI_BUILD_GUIDE.md
├── dashboard/
│   └── index.html                  # Offline-ready interactive BI dashboard
├── scripts/
│   ├── clean_and_transform.py      # ETL pipeline
│   ├── verify_test_cases.py        # Independent 3-genre & Top 10 verification
│   ├── verify_sql_sqlite.py        # SQL vs Python reconciliation
│   ├── generate_eda_charts_and_notebook.py
│   └── build_interactive_dashboard.py
├── sql/
│   ├── 01_ddl.sql
│   ├── 02_load_data.sql
│   ├── 03_analysis_queries.sql
│   ├── 04_views.sql
│   └── ctl/*.ctl                   # Oracle SQL*Loader control files
├── tests/
│   └── test_pipeline.py            # Pytest verification suite
├── requirements.txt
└── README.md
```

---

## Key Results & Acceptance Criteria Verification
- **Multi-Genre Normalization (`BRIDGE_MOVIE_GENRE`):** 3,875 multi-genre titles (avg 2.53 genres/movie, max 7) modeled with **Full-Credit**, **Primary-Genre**, and **Split-Weight (`1 / genre_count`)** attribution (`docs/problem_statement_and_kpis.md`).
- **Financial & Rating Edge Cases (`docs/data_quality_report.md`):**
  - **1,037** missing budgets (`budget = 0`) and **1,427** zero revenues (`revenue = 0`) converted to `NULL` with explicit audit flags.
  - **44** unit-scale anomalies (`0 < amount < $1,000`) excluded from Profit & ROI calculations, leaving **3,211** financially verified titles.
- **Manual 3-Genre Verification (`EXACT_MATCH` across Raw CSV, Star Schema, and SQL):**
  - **Action:** 1,154 movies | Avg Rating: **6.0156** | Total Revenue: **\$162.96B**
  - **Comedy:** 1,722 movies | Avg Rating: **5.9908** | Total Revenue: **\$122.76B**
  - **Drama:** 2,297 movies | Avg Rating: **6.4504** | Total Revenue: **\$119.71B**
- **Top 3 Most Profitable Movies (of Top 10 Verified):**
  1. *Avatar* (2009) — **\$2.55B** net profit
  2. *Titanic* (1997) — **\$1.65B** net profit
  3. *Jurassic World* (2015) — **\$1.36B** net profit

---

## Quickstart
```powershell
# 1. Activate environment & install dependencies
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Run ETL, verification, SQL reconciliation, and dashboard builder
python scripts/clean_and_transform.py
python scripts/verify_test_cases.py
python scripts/verify_sql_sqlite.py
python scripts/generate_eda_charts_and_notebook.py
python scripts/build_interactive_dashboard.py

# 3. Run automated test suite
pytest -v
```

Open `dashboard/index.html` in any web browser for the interactive dashboard, or follow `powerbi/POWERBI_BUILD_GUIDE.md` to export `.pbix` in Power BI Desktop.
