OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/processed/dim_movie.csv'
INTO TABLE dim_movie
TRUNCATE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    movie_id,
    title CHAR(300),
    original_title CHAR(300),
    original_language,
    release_date DATE "YYYY-MM-DD",
    release_year,
    release_month,
    decade,
    runtime_min,
    status,
    primary_genre,
    genre_count,
    director_name CHAR(200),
    top_lead_actor CHAR(200),
    production_country CHAR(100),
    production_company CHAR(200)
)
