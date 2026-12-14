OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/processed/fact_movie_performance.csv'
INTO TABLE fact_movie_performance
TRUNCATE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    movie_id,
    date_key,
    raw_budget_usd,
    raw_revenue_usd,
    budget_usd,
    revenue_usd,
    profit_usd,
    roi_pct,
    vote_average,
    vote_count,
    weighted_rating,
    popularity_score,
    is_missing_budget,
    is_zero_revenue,
    is_unit_scale_anomaly,
    has_valid_financials,
    is_zero_votes,
    has_missing_genres
)
