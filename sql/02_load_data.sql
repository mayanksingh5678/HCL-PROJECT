-- ============================================================================
-- Project 22: Movie Ratings and Box-Office Analysis
-- File: sql/02_load_data.sql
-- Dialect: Oracle SQL / SQL*Plus + SQL*Loader instructions
-- Description: Load order, SQL*Loader commands, and post-load reconciliation.
-- ============================================================================

-- 1) Recommended load order (parents before children to satisfy FK constraints):
--    a) DIM_MOVIE
--    b) DIM_GENRE
--    c) DIM_DATE
--    d) FACT_MOVIE_PERFORMANCE
--    e) BRIDGE_MOVIE_GENRE

-- 2) Run SQL*Loader from project root (replace <user>/<pass>@<service>):
--    sqlldr userid=<user>/<pass>@<service> control=sql/ctl/dim_movie.ctl log=sql/ctl/dim_movie.log
--    sqlldr userid=<user>/<pass>@<service> control=sql/ctl/dim_genre.ctl log=sql/ctl/dim_genre.log
--    sqlldr userid=<user>/<pass>@<service> control=sql/ctl/dim_date.ctl log=sql/ctl/dim_date.log
--    sqlldr userid=<user>/<pass>@<service> control=sql/ctl/fact_movie_performance.ctl log=sql/ctl/fact_movie_performance.log
--    sqlldr userid=<user>/<pass>@<service> control=sql/ctl/bridge_movie_genre.ctl log=sql/ctl/bridge_movie_genre.log

-- 3) Post-load reconciliation checks (run in SQL*Plus / SQL Developer):
SELECT 'DIM_MOVIE' AS table_name, COUNT(*) AS row_count FROM dim_movie
UNION ALL
SELECT 'DIM_GENRE', COUNT(*) FROM dim_genre
UNION ALL
SELECT 'DIM_DATE', COUNT(*) FROM dim_date
UNION ALL
SELECT 'FACT_MOVIE_PERFORMANCE', COUNT(*) FROM fact_movie_performance
UNION ALL
SELECT 'BRIDGE_MOVIE_GENRE', COUNT(*) FROM bridge_movie_genre;

-- Expected row counts after clean load:
-- DIM_MOVIE: 4,803
-- DIM_GENRE: 21
-- DIM_DATE: 3,280
-- FACT_MOVIE_PERFORMANCE: 4,803
-- BRIDGE_MOVIE_GENRE: 12,188

-- Verify referential integrity & totals match Python ETL summary
SELECT
    COUNT(*) AS total_movies,
    SUM(is_missing_budget) AS missing_budget_cnt,
    SUM(is_zero_revenue) AS zero_revenue_cnt,
    SUM(is_unit_scale_anomaly) AS unit_anomaly_cnt,
    SUM(has_valid_financials) AS valid_fin_cnt,
    ROUND(SUM(revenue_usd), 2) AS total_valid_revenue_usd,
    ROUND(SUM(profit_usd), 2) AS total_verified_profit_usd
FROM fact_movie_performance;
