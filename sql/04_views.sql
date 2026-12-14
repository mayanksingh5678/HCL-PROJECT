-- ============================================================================
-- Project 22: Movie Ratings and Box-Office Analysis
-- File: sql/04_views.sql
-- Dialect: Oracle SQL
-- Description: Reusable reporting views for Power BI & downstream consumers.
-- ============================================================================

CREATE OR REPLACE VIEW vw_genre_performance AS
SELECT
    g.genre_id,
    g.genre_name,
    COUNT(DISTINCT f.movie_id) AS movie_count,
    COUNT(CASE WHEN f.is_zero_votes = 0 THEN 1 END) AS voted_movie_count,
    ROUND(AVG(CASE WHEN f.is_zero_votes = 0 THEN f.vote_average END), 4) AS avg_rating_voted,
    ROUND(AVG(CASE WHEN f.is_zero_votes = 0 THEN f.weighted_rating END), 4) AS avg_weighted_rating,
    COUNT(f.revenue_usd) AS revenue_reporting_count,
    ROUND(NVL(SUM(f.revenue_usd), 0), 2) AS total_revenue_usd,
    ROUND(NVL(AVG(f.revenue_usd), 0), 2) AS avg_revenue_usd,
    COUNT(CASE WHEN f.has_valid_financials = 1 THEN 1 END) AS valid_fin_count,
    ROUND(NVL(SUM(f.profit_usd), 0), 2) AS total_profit_usd,
    ROUND(NVL(AVG(f.profit_usd), 0), 2) AS avg_profit_usd,
    ROUND(MEDIAN(CASE WHEN f.has_valid_financials = 1 THEN f.roi_pct END), 2) AS median_roi_pct,
    ROUND(SUM(NVL(f.revenue_usd, 0) * b.genre_split_weight), 2) AS split_weighted_revenue_usd
FROM dim_genre g
JOIN bridge_movie_genre b ON g.genre_id = b.genre_id
JOIN fact_movie_performance f ON b.movie_id = f.movie_id
GROUP BY g.genre_id, g.genre_name;

CREATE OR REPLACE VIEW vw_top10_profit_movies AS
SELECT *
FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY f.profit_usd DESC) AS profit_rank,
        m.movie_id,
        m.title,
        m.release_year,
        m.decade,
        m.primary_genre,
        m.director_name,
        f.budget_usd,
        f.revenue_usd,
        f.profit_usd,
        f.roi_pct,
        f.vote_average,
        f.vote_count,
        f.weighted_rating
    FROM fact_movie_performance f
    JOIN dim_movie m ON f.movie_id = m.movie_id
    WHERE f.has_valid_financials = 1
)
WHERE profit_rank <= 10;

CREATE OR REPLACE VIEW vw_yearly_box_office AS
SELECT
    d.year_num AS release_year,
    d.decade,
    COUNT(*) AS movie_count,
    ROUND(AVG(CASE WHEN f.is_zero_votes = 0 THEN f.vote_average END), 4) AS avg_rating_voted,
    ROUND(NVL(SUM(f.revenue_usd), 0), 2) AS total_revenue_usd,
    ROUND(NVL(AVG(f.revenue_usd), 0), 2) AS avg_revenue_usd,
    ROUND(NVL(SUM(f.profit_usd), 0), 2) AS total_profit_usd,
    COUNT(CASE WHEN f.has_valid_financials = 1 THEN 1 END) AS valid_fin_count
FROM fact_movie_performance f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_num, d.decade;

CREATE OR REPLACE VIEW vw_data_quality_audit AS
SELECT
    m.movie_id,
    m.title,
    m.release_year,
    m.primary_genre,
    m.genre_count,
    f.raw_budget_usd,
    f.raw_revenue_usd,
    f.vote_count,
    f.is_missing_budget,
    f.is_zero_revenue,
    f.is_unit_scale_anomaly,
    f.has_valid_financials,
    f.is_zero_votes,
    f.has_missing_genres
FROM dim_movie m
JOIN fact_movie_performance f ON m.movie_id = f.movie_id
WHERE f.is_missing_budget = 1
   OR f.is_zero_revenue = 1
   OR f.is_unit_scale_anomaly = 1
   OR f.is_zero_votes = 1
   OR f.has_missing_genres = 1;
