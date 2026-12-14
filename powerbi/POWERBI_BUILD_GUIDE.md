# Power BI Build & `.pbix` Export Guide

Because `.pbix` is a proprietary binary file created exclusively by **Microsoft Power BI Desktop**, this folder provides:
1. A Power BI Project scaffold (`MovieRatingsBoxOffice.pbip` + `MovieRatingsBoxOffice.SemanticModel/`)
2. All production DAX measures (`DAX_Measures.dax`)
3. Pre-cleaned star-schema CSVs (`../data/processed/*.csv`) and Oracle reporting views (`../sql/04_views.sql`)

*(If you don't have Power BI Desktop installed right now, open [../dashboard/index.html](../dashboard/index.html) in any browser for the full interactive dashboard with live slicers and drill-downs.)*

---

## Step-by-Step Instructions to Build & Save `.pbix` in Power BI Desktop

### 1. Load Data Sources
Open Power BI Desktop → **Get Data → Text/CSV** (or **Oracle Database** pointing to the views in `sql/04_views.sql`) and load:
- `data/processed/dim_movie.csv`
- `data/processed/dim_genre.csv`
- `data/processed/dim_date.csv`
- `data/processed/fact_movie_performance.csv`
- `data/processed/bridge_movie_genre.csv`

*(Ensure "Use First Row as Headers" and proper data types: `movie_id` = Whole Number, `budget_usd` / `revenue_usd` / `profit_usd` = Decimal/Fixed Decimal Currency, `release_date` / `full_date` = Date.)*

### 2. Configure Star-Schema Relationships (Model View)
Create these exact relationships:
1. `dim_movie[movie_id]` **(1)** ↔ **(1)** `fact_movie_performance[movie_id]` (Cross-filter: Single or Both)
2. `dim_date[date_key]` **(1)** → **(\*)** `fact_movie_performance[date_key]` (Cross-filter: Single)
3. `dim_movie[movie_id]` **(1)** ↔ **(\*)** `bridge_movie_genre[movie_id]` (**Cross-filter: Both**, so `dim_genre` filters `dim_movie` and `fact_movie_performance`)
4. `dim_genre[genre_id]` **(1)** → **(\*)** `bridge_movie_genre[genre_id]` (Cross-filter: Single)

### 3. Add Drill-Down Hierarchies & DAX Measures
- Create a **Release Calendar Hierarchy** on `dim_date`: `decade` → `year_num` → `quarter_label` → `month_name`
- Create a **Genre-to-Movie Hierarchy**: `dim_genre[genre_name]` → `dim_movie[title]` (or use `dim_movie[primary_genre]` → `dim_movie[title]` for non-overlapping drill-down)
- Paste the measures from `DAX_Measures.dax` into a dedicated `_Measures` table (or onto `fact_movie_performance`).

### 4. Recommended 3-Page Report Layout
- **Page 1: Executive Box-Office & Ratings Overview**
  - **KPI Cards (5):** `Total Movies`, `Total Box-Office Revenue (USD)`, `Total Net Profit (USD)`, `Average Rating (Voted)`, `Median ROI (%)`
  - **Slicers (4):** `dim_genre[genre_name]`, `dim_date[decade]`, `dim_date[year_num]` (Between slider), `fact_movie_performance[has_valid_financials]`
  - **Visuals:**
    - Clustered Bar Chart: Revenue & Average Rating by Genre (with drill-down to individual movies)
    - Line & Clustered Column Chart: Yearly Total Revenue vs. Average Rating (`dim_date` drill-down: Decade → Year → Quarter → Month)
    - Horizontal Bar Chart: **Top 10 Movies by Net Profit** (`Top N = 10` visual filter by `Total Net Profit (USD)`)
- **Page 2: Profitability, ROI & Rating Correlation**
  - Scatter Plot: `budget_usd` (X) vs `revenue_usd` (Y), Bubble Size = `vote_count`, Legend = `primary_genre`
  - Scatter Plot: `vote_average` (X) vs `profit_usd` (Y)
  - Matrix: Director Scorecard (`director_name`, Verified Movies, Avg Rating, Total Profit)
- **Page 3: Data Quality & Edge-Case Audit**
  - KPI Cards: `Missing Budget Movies` (1,037), `Zero Revenue Movies` (1,427), `Unit-Scale Anomaly Movies` (44), `Zero-Vote Movies` (62)
  - Detail Table: Filtered to flagged records for anomaly inspection

### 5. Export `.pbix`
Click **File → Save As → `powerbi/Movie_Ratings_Box_Office_Dashboard.pbix`**.
