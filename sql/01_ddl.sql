-- ============================================================================
-- Project 22: Movie Ratings and Box-Office Analysis
-- File: sql/01_ddl.sql
-- Dialect: Oracle SQL (12c / 19c / 21c / 23ai compatible)
-- Description: Star schema DDL with bridge table for multi-genre attribution.
-- ============================================================================

-- Drop existing tables in dependency order (safe re-run block)
BEGIN EXECUTE IMMEDIATE 'DROP TABLE bridge_movie_genre CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE fact_movie_performance CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_movie CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_genre CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/
BEGIN EXECUTE IMMEDIATE 'DROP TABLE dim_date CASCADE CONSTRAINTS'; EXCEPTION WHEN OTHERS THEN IF SQLCODE != -942 THEN RAISE; END IF; END;
/

-- ----------------------------------------------------------------------------
-- 1. DIM_MOVIE: Core descriptive movie attributes (grain: 1 row per movie_id)
-- ----------------------------------------------------------------------------
CREATE TABLE dim_movie (
    movie_id            NUMBER(10)      NOT NULL,
    title               VARCHAR2(300)   NOT NULL,
    original_title      VARCHAR2(300),
    original_language   VARCHAR2(16),
    release_date        DATE,
    release_year        NUMBER(4),
    release_month       NUMBER(2),
    decade              VARCHAR2(10),
    runtime_min         NUMBER(6, 1),
    status              VARCHAR2(40),
    primary_genre       VARCHAR2(60)    NOT NULL,
    genre_count         NUMBER(2)       NOT NULL,
    director_name       VARCHAR2(200),
    top_lead_actor      VARCHAR2(200),
    production_country  VARCHAR2(100),
    production_company  VARCHAR2(200),
    CONSTRAINT pk_dim_movie PRIMARY KEY (movie_id),
    CONSTRAINT chk_dim_movie_genre_cnt CHECK (genre_count >= 1)
);

-- ----------------------------------------------------------------------------
-- 2. DIM_GENRE: Normalized genre lookup (20 TMDB genres + 'Unspecified')
-- ----------------------------------------------------------------------------
CREATE TABLE dim_genre (
    genre_id            NUMBER(5)       NOT NULL,
    genre_name          VARCHAR2(60)    NOT NULL,
    CONSTRAINT pk_dim_genre PRIMARY KEY (genre_id),
    CONSTRAINT uq_dim_genre_name UNIQUE (genre_name)
);

-- ----------------------------------------------------------------------------
-- 3. DIM_DATE: Release calendar hierarchy for Power BI drill-down
-- ----------------------------------------------------------------------------
CREATE TABLE dim_date (
    date_key            NUMBER(8)       NOT NULL,
    full_date           DATE            NOT NULL,
    year_num            NUMBER(4)       NOT NULL,
    quarter_num         NUMBER(1)       NOT NULL,
    quarter_label       VARCHAR2(8)     NOT NULL,
    month_num           NUMBER(2)       NOT NULL,
    month_name          VARCHAR2(15)    NOT NULL,
    decade              VARCHAR2(10)    NOT NULL,
    CONSTRAINT pk_dim_date PRIMARY KEY (date_key),
    CONSTRAINT chk_dim_date_qtr CHECK (quarter_num BETWEEN 1 AND 4),
    CONSTRAINT chk_dim_date_mo  CHECK (month_num BETWEEN 1 AND 12)
);

-- ----------------------------------------------------------------------------
-- 4. FACT_MOVIE_PERFORMANCE: Financial & rating measures (grain: 1 per movie)
-- ----------------------------------------------------------------------------
CREATE TABLE fact_movie_performance (
    movie_id                NUMBER(10)      NOT NULL,
    date_key                NUMBER(8),
    raw_budget_usd          NUMBER(15, 2)   NOT NULL,
    raw_revenue_usd         NUMBER(15, 2)   NOT NULL,
    budget_usd              NUMBER(15, 2),
    revenue_usd             NUMBER(15, 2),
    profit_usd              NUMBER(15, 2),
    roi_pct                 NUMBER(12, 2),
    vote_average            NUMBER(4, 2),
    vote_count              NUMBER(10)      NOT NULL,
    weighted_rating         NUMBER(6, 4),
    popularity_score        NUMBER(12, 4),
    is_missing_budget       NUMBER(1)       NOT NULL,
    is_zero_revenue         NUMBER(1)       NOT NULL,
    is_unit_scale_anomaly   NUMBER(1)       NOT NULL,
    has_valid_financials    NUMBER(1)       NOT NULL,
    is_zero_votes           NUMBER(1)       NOT NULL,
    has_missing_genres      NUMBER(1)       NOT NULL,
    CONSTRAINT pk_fact_movie_perf PRIMARY KEY (movie_id),
    CONSTRAINT fk_fact_movie FOREIGN KEY (movie_id) REFERENCES dim_movie (movie_id),
    CONSTRAINT fk_fact_date  FOREIGN KEY (date_key) REFERENCES dim_date (date_key),
    CONSTRAINT chk_flags_binary CHECK (
        is_missing_budget IN (0, 1)
        AND is_zero_revenue IN (0, 1)
        AND is_unit_scale_anomaly IN (0, 1)
        AND has_valid_financials IN (0, 1)
        AND is_zero_votes IN (0, 1)
        AND has_missing_genres IN (0, 1)
    )
);

-- ----------------------------------------------------------------------------
-- 5. BRIDGE_MOVIE_GENRE: Many-to-many movie <-> genre resolution
-- ----------------------------------------------------------------------------
CREATE TABLE bridge_movie_genre (
    movie_id            NUMBER(10)      NOT NULL,
    genre_id            NUMBER(5)       NOT NULL,
    genre_position      NUMBER(2)       NOT NULL,
    is_primary_genre    NUMBER(1)       NOT NULL,
    genre_split_weight  NUMBER(8, 6)    NOT NULL,
    CONSTRAINT pk_bridge_movie_genre PRIMARY KEY (movie_id, genre_id),
    CONSTRAINT fk_bridge_movie FOREIGN KEY (movie_id) REFERENCES dim_movie (movie_id),
    CONSTRAINT fk_bridge_genre FOREIGN KEY (genre_id) REFERENCES dim_genre (genre_id),
    CONSTRAINT chk_bridge_primary CHECK (is_primary_genre IN (0, 1))
);

-- Performance indexes for analytical joins & Power BI queries
CREATE INDEX idx_dim_movie_year    ON dim_movie (release_year);
CREATE INDEX idx_fact_date_key     ON fact_movie_performance (date_key);
CREATE INDEX idx_fact_valid_fin    ON fact_movie_performance (has_valid_financials, profit_usd DESC);
CREATE INDEX idx_bridge_genre_id   ON bridge_movie_genre (genre_id, movie_id);
