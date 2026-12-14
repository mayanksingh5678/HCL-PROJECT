# Movie Ratings and Box-Office Analysis — Problem Statement & KPI Definitions

## 1. Business Problem Statement
Film studios, streaming platforms, and distribution analysts need a unified view of how **audience reception (ratings & vote volume)** relates to **financial performance (budget, box-office revenue, net profit, and ROI)** across **genres, release years, and decades**.

In raw public movie metadata (TMDB 5000), financial and rating signals suffer from structural complexities:
- **Multi-genre classification:** A single title frequently belongs to 2–7 genres (e.g., *Avatar* is Action, Adventure, Fantasy, and Science Fiction). Naive string-splitting or unnormalized joins either lose secondary genres or silently inflate studio-wide revenue totals.
- **Unreported & zero-value financials:** Over 20% of titles report `budget = 0` and nearly 30% report `revenue = 0`, while a small subset contains unit-scale anomalies (e.g., `budget = 10` representing \$10M). Treating zeros as real \$0 budgets or \$0 box-office returns severely distorts average revenue, profit, and ROI.
- **Low-vote rating bias:** Titles with 1–5 votes can exhibit extreme `10.0` or `0.0` ratings, skewing raw genre rating averages unless weighted or filtered.

This project delivers an end-to-end **Python → Oracle SQL → Power BI** analytics pipeline that cleans and merges movie metadata and credits, enforces explicit financial data-quality flags, models a many-to-many star schema, reconciles every metric across tools, and visualizes genre, yearly, and top-profit insights.

---

## 2. Dataset Overview
- **Source:** TMDB 5000 Movie Dataset (originally sourced from Kaggle / The Movie Database)
  - `data/raw/tmdb_5000_movies.csv` (4,803 movies, 20 columns: financials, genres, ratings, popularity, release metadata)
  - `data/raw/tmdb_5000_credits.csv` (4,803 movies, 4 columns: `movie_id`, `title`, `cast`, `crew`)
- **Join Key:** `tmdb_5000_movies.id = tmdb_5000_credits.movie_id` (1:1 merge verified in Python)

---

## 3. Multi-Genre Handling Policy (Explicitly Documented)
Because movies have an average of **2.53 genres** (up to 7 per movie, and 28 with empty `[]` genres assigned to `'Unspecified'`), we normalize genres into `BRIDGE_MOVIE_GENRE` with three supported lenses:

1. **Full-Credit Genre Attribution (Primary Reporting Lens):**
   - Each movie's rating, budget, revenue, and profit are attributed in full to every genre tag it carries.
   - *Use case:* Answering *"How do movies tagged as Action perform on average rating and gross box-office?"*
   - *Important caveat:* Genre-level revenue sums are **non-additive** across genres (their sum exceeds the unique-title global box office because multi-genre blockbusters appear in each tagged genre).
2. **Primary Genre Attribution (`IS_PRIMARY_GENRE = 1`):**
   - Uses only the first genre listed in the TMDB `genres` array so that movie counts and revenues sum cleanly to 100% of the catalog.
3. **Proportional Split Weight (`GENRE_SPLIT_WEIGHT = 1 / GENRE_COUNT`):**
   - Divides each movie's budget, revenue, and profit equally across its tagged genres for additive financial rollups without dropping secondary genres.

---

## 4. KPI Definitions

| KPI | Formula / Rule | Scope / Filter | Business Interpretation |
|---|---|---|---|
| **Total Movies** | `COUNT(DISTINCT movie_id)` | All 4,803 titles | Catalog coverage across years/genres |
| **Total Box-Office Revenue (USD)** | `SUM(revenue_usd)` | `raw_revenue_usd > 0` | Gross theatrical revenue |
| **Total Production Budget (USD)** | `SUM(budget_usd)` | `raw_budget_usd > 0` | Production investment |
| **Net Profit (USD)** | `revenue_usd - budget_usd` | `has_valid_financials = 1` (`raw_budget >= 1000` AND `raw_revenue >= 1000`) | True box-office surplus excluding unreported/unit-scaled entries |
| **Average Profit (USD)** | `AVG(profit_usd)` | `has_valid_financials = 1` | Mean financial return per verified title |
| **ROI (%)** | `((revenue_usd - budget_usd) / budget_usd) * 100` | `has_valid_financials = 1` | Return on production budget; unit-scale anomalies (`< $1,000`) excluded to prevent synthetic 1,000,000%+ spikes |
| **Median ROI (%)** | `MEDIAN(roi_pct)` | `has_valid_financials = 1` | Outlier-resistant typical return (since micro-budget hits skew the mean) |
| **Average Rating** | `AVG(vote_average)` | `vote_count > 0` (and also reported across all titles for audit reconciliation) | Mean TMDB user score (0–10 scale) |
| **Weighted Rating (IMDb Bayesian)** | `(v / (v + m)) * R + (m / (v + m)) * C` where `v = vote_count`, `R = vote_average`, `C = catalog mean vote_average`, `m = 500` | `vote_count > 0` | Penalizes low-vote outliers while preserving popular high-rated titles |
| **Rating-to-Revenue Correlation** | Pearson `r(vote_average, revenue_usd)` | `has_valid_financials = 1` and `vote_count > 0` | Measures strength of link between critical score and box-office gross |
| **Profitable Movie Rate (%)** | `SUM(CASE WHEN profit_usd > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)` | `has_valid_financials = 1` | Share of financially verified releases that broke even on theatrical gross |
