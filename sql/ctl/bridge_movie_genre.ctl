OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/processed/bridge_movie_genre.csv'
INTO TABLE bridge_movie_genre
TRUNCATE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    movie_id,
    genre_id,
    genre_position,
    is_primary_genre,
    genre_split_weight
)
