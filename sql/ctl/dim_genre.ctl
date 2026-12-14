OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/processed/dim_genre.csv'
INTO TABLE dim_genre
TRUNCATE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    genre_id,
    genre_name
)
