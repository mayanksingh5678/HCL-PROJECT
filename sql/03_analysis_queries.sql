-- ============================================================================
-- Project 22: Movie Ratings and Box-Office Analysis
-- File: sql/03_analysis_queries.sql
-- Dialect: Oracle SQL
-- Description: Analytical queries for genres, top profit, yearly trends, and DQ.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1. Genre-Level Ratings & Box-Office Revenue (Full-Credit Attribution)
--     Note: Each multi-genre movie contributes its full rating & financials to
--     each tagged genre via BRIDGE_MOVIE_GENRE.
-- ----------------------------------------------------------------------------
SELECT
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
    ROUND(MEDIAN(CASE WHEN f.has_valid_financials = 1 THEN f.roi_pct END), 2) AS median_roi_pct
FROM dim_genre g
JOIN bridge_movie_genre b
    ON g.genre_id = b.genre_id
JOIN fact_movie_performance f
    ON b.movie_id = f.movie_id
GROUP BY g.genre_name
ORDER BY total_revenue_usd DESC;

-- ----------------------------------------------------------------------------
-- Q2. Genre-Level Additive Revenue Comparison (Split-Weight vs Primary Genre)
--     Avoids cross-genre double counting when rolling up to studio-wide totals.
-- ----------------------------------------------------------------------------
SELECT
    g.genre_name,
    ROUND(SUM(NVL(f.revenue_usd, 0) * b.genre_split_weight), 2) AS split_weighted_revenue_usd,
    ROUND(SUM(CASE WHEN b.is_primary_genre = 1 THEN NVL(f.revenue_usd, 0) ELSE 0 END), 2) AS primary_genre_revenue_usd,
    ROUND(SUM(NVL(f.profit_usd, 0) * b.genre_split_weight), 2) AS split_weighted_profit_usd
FROM dim_genre g
JOIN bridge_movie_genre b
    ON g.genre_id = b.genre_id
JOIN fact_movie_performance f
    ON b.movie_id = f.movie_id
GROUP BY g.genre_name
ORDER BY split_weighted_revenue_usd DESC;

-- ----------------------------------------------------------------------------
-- Q3. Top 10 Movies by Net Profit (Verified Financials Only)
-- ----------------------------------------------------------------------------
SELECT *
FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY f.profit_usd DESC) AS profit_rank,
        m.movie_id,
        m.title,
        m.release_year,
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
    JOIN dim_movie m
        ON f.movie_id = m.movie_id
    WHERE f.has_valid_financials = 1
)
WHERE profit_rank <= 10
ORDER BY profit_rank, movie_id;

-- ----------------------------------------------------------------------------
-- Q4. Yearly Box-Office & Rating Trends with 3-Year Rolling Revenue Average
-- ----------------------------------------------------------------------------
WITH yearly_agg AS (
    SELECT
        d.year_num AS release_year,
        COUNT(*) AS movie_count,
        ROUND(AVG(CASE WHEN f.is_zero_votes = 0 THEN f.vote_average END), 4) AS avg_rating_voted,
        ROUND(NVL(SUM(f.revenue_usd), 0), 2) AS total_revenue_usd,
        ROUND(NVL(AVG(f.revenue_usd), 0), 2) AS avg_revenue_usd,
        ROUND(NVL(SUM(f.profit_usd), 0), 2) AS total_profit_usd
    FROM fact_movie_performance f
    JOIN dim_date d
        ON f.date_key = d.date_key
    GROUP BY d.year_num
)
SELECT
    release_year,
    movie_count,
    avg_rating_voted,
    total_revenue_usd,
    avg_revenue_usd,
    total_profit_usd,
    ROUND(
        AVG(total_revenue_usd) OVER (
            ORDER BY release_year
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS rolling_3yr_revenue_usd
FROM yearly_agg
ORDER BY release_year;

-- ----------------------------------------------------------------------------
-- Q5. Rating Tier vs Box-Office Performance & Correlation Check
-- ----------------------------------------------------------------------------
SELECT
    CASE
        WHEN vote_average >= 7.5 THEN 'High (>= 7.5)'
        WHEN vote_average >= 6.0 THEN 'Good (6.0 - 7.49)'
        WHEN vote_average >= 4.5 THEN 'Average (4.5 - 5.99)'
        ELSE 'Low (< 4.5)'
    END AS rating_tier,
    COUNT(*) AS movie_count,
    ROUND(AVG(budget_usd), 2) AS avg_budget_usd,
    ROUND(AVG(revenue_usd), 2) AS avg_revenue_usd,
    ROUND(AVG(profit_usd), 2) AS avg_profit_usd,
    ROUND(MEDIAN(roi_pct), 2) AS median_roi_pct
FROM fact_movie_performance
WHERE has_valid_financials = 1
  AND is_zero_votes = 0
GROUP BY
    CASE
        WHEN vote_average >= 7.5 THEN 'High (>= 7.5)'
        WHEN vote_average >= 6.0 THEN 'Good (6.0 - 7.49)'
        WHEN vote_average >= 4.5 THEN 'Average (4.5 - 5.99)'
        ELSE 'Low (< 4.5)'
    END
ORDER BY avg_revenue_usd DESC;

SELECT
    ROUND(CORR(budget_usd, revenue_usd), 4) AS corr_budget_revenue,
    ROUND(CORR(vote_average, revenue_usd), 4) AS corr_rating_revenue,
    ROUND(CORR(vote_count, revenue_usd), 4) AS corr_votes_revenue
FROM fact_movie_performance
WHERE has_valid_financials = 1
  AND is_zero_votes = 0;

-- ----------------------------------------------------------------------------
-- Q6. Data-Quality Edge Case Audit (Missing Budget, Zero Revenue, Multi-Genre)
-- ----------------------------------------------------------------------------
SELECT
    COUNT(*) AS total_movies,
    SUM(is_missing_budget) AS missing_budget_movies,
    SUM(is_zero_revenue) AS zero_revenue_movies,
    SUM(is_unit_scale_anomaly) AS unit_scale_anomaly_movies,
    SUM(has_valid_financials) AS verified_financial_movies,
    SUM(is_zero_votes) AS zero_vote_movies,
    SUM(has_missing_genres) AS missing_genre_movies
FROM fact_movie_performance;

-- Top 10 Directors by Total Profit (minimum 3 financially verified releases)
SELECT *
FROM (
    SELECT
        m.director_name,
        COUNT(*) AS verified_movies,
        ROUND(AVG(f.vote_average), 2) AS avg_rating,
        ROUND(SUM(f.revenue_usd), 2) AS total_revenue_usd,
        ROUND(SUM(f.profit_usd), 2) AS total_profit_usd,
        RANK() OVER (ORDER BY SUM(f.profit_usd) DESC) AS director_rank
    FROM fact_movie_performance f
    JOIN dim_movie m
        ON f.movie_id = m.movie_id
    WHERE f.has_valid_financials = 1
      AND m.director_name <> 'Unknown'
    GROUP BY m.director_name
    HAVING COUNT(*) >= 3
)
WHERE director_rank <= 10
ORDER BY director_rank;
