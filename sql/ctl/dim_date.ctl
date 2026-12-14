OPTIONS (SKIP=1)
LOAD DATA
INFILE 'data/processed/dim_date.csv'
INTO TABLE dim_date
TRUNCATE
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    date_key,
    full_date DATE "YYYY-MM-DD",
    year_num,
    quarter_num,
    quarter_label,
    month_num,
    month_name,
    decade
)
