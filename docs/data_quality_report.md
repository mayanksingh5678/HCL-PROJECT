# Data Quality & Verification Report

## 1. Source Ingestion & Join Reconciliation
| Metric | Value | Verification Status |
|---|---:|---|
| Raw `tmdb_5000_movies.csv` rows | 4,803 | Unique `id` = 4,803 |
| Raw `tmdb_5000_credits.csv` rows | 4,803 | Unique `movie_id` = 4,803 |
| Inner join (`id = movie_id`, 1:1) | 4,803 | 0 dropped rows; 0 title mismatches |
| `DIM_MOVIE` rows | 4,803 | 100% matched |
| `FACT_MOVIE_PERFORMANCE` rows | 4,803 | 100% matched |
| `DIM_GENRE` rows | 21 | 20 TMDB genres + `Unspecified` |
| `BRIDGE_MOVIE_GENRE` rows | 12,188 | Average 2.5318 genres/movie (max 7) |
| `DIM_DATE` rows | 3,280 | Unique valid release dates (1916–2017) |

---

## 2. Key Test Cases & Edge-Case Handling

| Test Case | Count | % of Catalog | Observed Issue | Implemented Rule |
|---|---:|---:|---|---|
| **Missing Budget** (`budget = 0`) | 1,037 | 21.59% | Unreported budgets encoded as `0` | Flagged via `is_missing_budget = 1`; `budget_usd` set to `NULL` so average budget is never deflated; excluded from Profit & ROI |
| **Zero Revenue** (`revenue = 0`) | 1,427 | 29.71% | Unreported box-office encoded as `0` | Flagged via `is_zero_revenue = 1`; `revenue_usd` set to `NULL`; excluded from average revenue, Profit & ROI |
| **Unit-Scale Anomalies** (`0 < amount < $1,000`) | 44 | 0.92% | Values like `budget = 10` (likely \$10M) produce artificial >1,000,000% ROI | Flagged via `is_unit_scale_anomaly = 1`; excluded from `has_valid_financials = 1`, `profit_usd`, and `roi_pct` |
| **Verified Financials** (`budget >= $1,000` & `revenue >= $1,000`) | 3,211 | 66.85% | Clean financial subset | `has_valid_financials = 1`; used for Net Profit, Top 10 Profit Leaderboard, and ROI |
| **Multiple Genres per Movie** | 3,875 | 80.68% | Movies carry 2–7 genre tags | Normalized into `BRIDGE_MOVIE_GENRE` supporting Full-Credit, Primary-Genre, and `1 / genre_count` Split-Weight attribution |
| **Missing Genres** (`genres = []`) | 28 | 0.58% | Empty JSON array | Flagged via `has_missing_genres = 1` and mapped to `'Unspecified'` in `DIM_GENRE` |
| **Zero Votes** (`vote_count = 0`) | 62 | 1.29% | TMDB stores `vote_average = 0.0` when `vote_count = 0` | Flagged via `is_zero_votes = 1`; excluded from `Avg Rating (Voted)` and `weighted_rating` |
| **Missing Release Date** | 1 | 0.02% | Null `release_date` | `date_key = NULL` in `FACT_MOVIE_PERFORMANCE`; handled via `LEFT JOIN` when scanning full catalog |
| **Missing Runtime** | 2 | 0.04% | Null `runtime` | Preserved as `NULL` in `DIM_MOVIE.runtime_min` |
| **Duplicate Titles** | 3 | 0.06% | Remakes/homonyms share title (unique `movie_id`) | Keyed strictly by `movie_id`, never by `title` |

---

## 3. Manual 3-Genre Verification (Raw CSV vs. Star Schema vs. SQL)
To verify correctness independently of ETL tables, [scripts/verify_test_cases.py](../scripts/verify_test_cases.py) parses raw JSON in `tmdb_5000_movies.csv` and compares against both the Star Schema CSVs and SQLite SQL execution ([scripts/verify_sql_sqlite.py](../scripts/verify_sql_sqlite.py)):

| Benchmark Genre | Raw Movie Count | Star Schema & SQL Count | Avg Rating (`vote_count > 0`) | Total Box-Office Revenue (USD) | Verified Profit (USD) | Status |
|---|---:|---:|---:|---:|---:|---|
| **Action** | 1,154 | 1,154 | 6.0156 | \$162,959,914,515.00 | \$105,041,561,773.00 | `EXACT_MATCH` |
| **Comedy** | 1,722 | 1,722 | 5.9908 | \$122,760,517,608.00 | \$80,319,039,894.00 | `EXACT_MATCH` |
| **Drama** | 2,297 | 2,297 | 6.4504 | \$119,710,983,984.00 | \$74,867,611,658.00 | `EXACT_MATCH` |

- **SQL ↔ Python Reconciliation:** All **21 genres**, **90 release years**, and **Top 10 movies by profit** match exactly across Python and SQL queries.
