# Star Schema & Entity-Relationship Diagram

The analytical data model follows a **Kimball-style Star Schema** with a **many-to-many Genre Bridge (`BRIDGE_MOVIE_GENRE`)** to handle multiple genres per movie cleanly without duplicating fact rows in `FACT_MOVIE_PERFORMANCE`.

## Star Schema Diagram

```mermaid
erDiagram
    DIM_MOVIE {
        NUMBER movie_id PK
        VARCHAR2 title
        VARCHAR2 original_title
        VARCHAR2 original_language
        DATE release_date
        NUMBER release_year
        NUMBER release_month
        VARCHAR2 decade
        NUMBER runtime_min
        VARCHAR2 status
        VARCHAR2 primary_genre
        NUMBER genre_count
        VARCHAR2 director_name
        VARCHAR2 top_lead_actor
        VARCHAR2 production_country
        VARCHAR2 production_company
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date
        NUMBER year_num
        NUMBER quarter_num
        VARCHAR2 quarter_label
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 decade
    }

    DIM_GENRE {
        NUMBER genre_id PK
        VARCHAR2 genre_name
    }

    FACT_MOVIE_PERFORMANCE {
        NUMBER movie_id PK
        NUMBER date_key FK
        NUMBER raw_budget_usd
        NUMBER raw_revenue_usd
        NUMBER budget_usd
        NUMBER revenue_usd
        NUMBER profit_usd
        NUMBER roi_pct
        NUMBER vote_average
        NUMBER vote_count
        NUMBER weighted_rating
        NUMBER popularity_score
        NUMBER is_missing_budget
        NUMBER is_zero_revenue
        NUMBER is_unit_scale_anomaly
        NUMBER has_valid_financials
        NUMBER is_zero_votes
        NUMBER has_missing_genres
    }

    BRIDGE_MOVIE_GENRE {
        NUMBER movie_id FK
        NUMBER genre_id FK
        NUMBER genre_position
        NUMBER is_primary_genre
        NUMBER genre_split_weight
    }

    DIM_MOVIE ||--|| FACT_MOVIE_PERFORMANCE : "1:1 movie grain"
    DIM_DATE ||--o{ FACT_MOVIE_PERFORMANCE : "release date"
    DIM_MOVIE ||--|{ BRIDGE_MOVIE_GENRE : "tagged genres"
    DIM_GENRE ||--|{ BRIDGE_MOVIE_GENRE : "genre lookup"
```

## Design Rationale
1. **Why a Bridge Table (`BRIDGE_MOVIE_GENRE`)?**
   - Storing genres as a comma-separated string in `DIM_MOVIE` prevents indexed SQL joins and Power BI genre slicers.
   - Joining `FACT_MOVIE_PERFORMANCE` directly to an exploded movie-genre table at the fact grain would multiply `SUM(revenue_usd)` by 2.53x globally. Separating `BRIDGE_MOVIE_GENRE` keeps `FACT_MOVIE_PERFORMANCE` strictly at **1 row per movie (`movie_id`)** while allowing genre-level slicing via `DIM_GENRE`.
2. **Why `RAW_*` alongside cleaned `BUDGET_USD` / `REVENUE_USD`?**
   - Preserves auditability: raw `0` values remain visible for data-quality reporting, while cleaned columns store `NULL` for missing/zero financials so `AVG(revenue_usd)` and `AVG(budget_usd)` are never dragged down by missing zeros.
3. **Why `DIM_DATE`?**
   - Enables Power BI drill-down hierarchies (`Decade → Year → Quarter → Month → Full Date`) and clean year-over-year aggregations in Oracle SQL.
