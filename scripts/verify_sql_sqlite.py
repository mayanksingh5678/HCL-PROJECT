"""Load processed star-schema CSVs into SQLite and reconcile SQL outputs against Python."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DB_PATH = PROCESSED_DIR / "tmdb_analytics.db"


def load_sqlite_star_schema(conn: sqlite3.Connection) -> None:
    """Create SQLite star-schema tables with FKs and load processed CSVs."""
    conn.execute("PRAGMA foreign_keys = OFF;")
    for tbl in [
        "bridge_movie_genre",
        "fact_movie_performance",
        "dim_date",
        "dim_genre",
        "dim_movie",
    ]:
        conn.execute(f"DROP TABLE IF EXISTS {tbl};")

    conn.executescript(
        """
        CREATE TABLE dim_movie (
            movie_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            original_title TEXT,
            original_language TEXT,
            release_date TEXT,
            release_year INTEGER,
            release_month INTEGER,
            decade TEXT,
            runtime_min REAL,
            status TEXT,
            primary_genre TEXT NOT NULL,
            genre_count INTEGER NOT NULL,
            director_name TEXT,
            top_lead_actor TEXT,
            production_country TEXT,
            production_company TEXT
        );

        CREATE TABLE dim_genre (
            genre_id INTEGER PRIMARY KEY,
            genre_name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE dim_date (
            date_key INTEGER PRIMARY KEY,
            full_date TEXT NOT NULL,
            year_num INTEGER NOT NULL,
            quarter_num INTEGER NOT NULL,
            quarter_label TEXT NOT NULL,
            month_num INTEGER NOT NULL,
            month_name TEXT NOT NULL,
            decade TEXT NOT NULL
        );

        CREATE TABLE fact_movie_performance (
            movie_id INTEGER PRIMARY KEY REFERENCES dim_movie(movie_id),
            date_key INTEGER REFERENCES dim_date(date_key),
            raw_budget_usd REAL NOT NULL,
            raw_revenue_usd REAL NOT NULL,
            budget_usd REAL,
            revenue_usd REAL,
            profit_usd REAL,
            roi_pct REAL,
            vote_average REAL,
            vote_count INTEGER NOT NULL,
            weighted_rating REAL,
            popularity_score REAL,
            is_missing_budget INTEGER NOT NULL,
            is_zero_revenue INTEGER NOT NULL,
            is_unit_scale_anomaly INTEGER NOT NULL,
            has_valid_financials INTEGER NOT NULL,
            is_zero_votes INTEGER NOT NULL,
            has_missing_genres INTEGER NOT NULL
        );

        CREATE TABLE bridge_movie_genre (
            movie_id INTEGER NOT NULL REFERENCES dim_movie(movie_id),
            genre_id INTEGER NOT NULL REFERENCES dim_genre(genre_id),
            genre_position INTEGER NOT NULL,
            is_primary_genre INTEGER NOT NULL,
            genre_split_weight REAL NOT NULL,
            PRIMARY KEY (movie_id, genre_id)
        );
        """
    )
    conn.execute("PRAGMA foreign_keys = ON;")

    for table in [
        "dim_movie",
        "dim_genre",
        "dim_date",
        "fact_movie_performance",
        "bridge_movie_genre",
    ]:
        df = pd.read_csv(PROCESSED_DIR / f"{table}.csv")
        df.to_sql(table, conn, if_exists="append", index=False)


def reconcile_sql_vs_python(conn: sqlite3.Connection) -> dict[str, object]:
    """Run SQL analytical queries and assert exact match with Python summaries."""
    sql_genre = pd.read_sql_query(
        """
        SELECT
            g.genre_name,
            COUNT(DISTINCT f.movie_id) AS movie_count,
            COUNT(CASE WHEN f.is_zero_votes = 0 THEN 1 END) AS voted_movie_count,
            ROUND(AVG(CASE WHEN f.is_zero_votes = 0 THEN f.vote_average END), 4) AS avg_rating_voted,
            ROUND(COALESCE(SUM(f.revenue_usd), 0), 2) AS total_revenue_usd,
            ROUND(COALESCE(AVG(f.revenue_usd), 0), 2) AS avg_revenue_usd,
            COUNT(CASE WHEN f.has_valid_financials = 1 THEN 1 END) AS valid_fin_count,
            ROUND(COALESCE(SUM(f.profit_usd), 0), 2) AS total_profit_usd
        FROM dim_genre g
        JOIN bridge_movie_genre b ON g.genre_id = b.genre_id
        JOIN fact_movie_performance f ON b.movie_id = f.movie_id
        GROUP BY g.genre_name
        ORDER BY total_revenue_usd DESC;
        """,
        conn,
    )

    py_genre = pd.read_csv(PROCESSED_DIR / "genre_summary.csv")
    merged_g = sql_genre.merge(py_genre, on="genre_name", suffixes=("_sql", "_py"))
    assert len(merged_g) == len(py_genre) == 21
    assert (merged_g["movie_count_sql"] == merged_g["movie_count_py"]).all()
    assert (merged_g["avg_rating_voted_sql"].fillna(-1) == merged_g["avg_rating_voted_py"].fillna(-1)).all()
    assert (merged_g["total_revenue_usd_sql"] == merged_g["total_revenue_usd_py"]).all()
    assert (merged_g["total_profit_usd_sql"] == merged_g["total_profit_usd_py"]).all()

    sql_top10 = pd.read_sql_query(
        """
        SELECT
            m.movie_id,
            m.title,
            m.release_year,
            m.primary_genre,
            f.profit_usd,
            f.vote_average
        FROM fact_movie_performance f
        JOIN dim_movie m ON f.movie_id = m.movie_id
        WHERE f.has_valid_financials = 1
        ORDER BY f.profit_usd DESC
        LIMIT 10;
        """,
        conn,
    )
    py_top10 = pd.read_csv(PROCESSED_DIR / "top10_profit_movies.csv")
    assert list(sql_top10["movie_id"]) == list(py_top10["movie_id"])
    assert (sql_top10["profit_usd"] == py_top10["profit_usd"]).all()

    sql_year = pd.read_sql_query(
        """
        SELECT
            d.year_num AS release_year,
            COUNT(*) AS movie_count,
            ROUND(AVG(CASE WHEN f.is_zero_votes = 0 THEN f.vote_average END), 4) AS avg_rating_voted,
            ROUND(COALESCE(SUM(f.revenue_usd), 0), 2) AS total_revenue_usd,
            ROUND(COALESCE(SUM(f.profit_usd), 0), 2) AS total_profit_usd
        FROM fact_movie_performance f
        JOIN dim_date d ON f.date_key = d.date_key
        GROUP BY d.year_num
        ORDER BY d.year_num;
        """,
        conn,
    )
    py_year = pd.read_csv(PROCESSED_DIR / "year_summary.csv")
    merged_y = sql_year.merge(py_year, on="release_year", suffixes=("_sql", "_py"))
    assert len(merged_y) == len(py_year)
    assert (merged_y["movie_count_sql"] == merged_y["movie_count_py"]).all()
    assert (merged_y["total_revenue_usd_sql"] == merged_y["total_revenue_usd_py"]).all()
    assert (merged_y["total_profit_usd_sql"] == merged_y["total_profit_usd_py"]).all()

    return {
        "genres_reconciled": int(len(merged_g)),
        "years_reconciled": int(len(merged_y)),
        "top10_profit_reconciled": int(len(sql_top10)),
        "status": "ALL_SQL_PYTHON_RECONCILED",
    }


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    with sqlite3.connect(DB_PATH) as conn:
        load_sqlite_star_schema(conn)
        result = reconcile_sql_vs_python(conn)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
