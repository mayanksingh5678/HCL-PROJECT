"""Automated test suite verifying ETL test cases, 3-genre verification, and SQL reconciliation."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from scripts.clean_and_transform import load_and_merge_raw, transform_star_schema
from scripts.verify_sql_sqlite import load_sqlite_star_schema, reconcile_sql_vs_python
from scripts.verify_test_cases import BENCHMARK_GENRES, manual_raw_genre_check


ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


def test_star_schema_outputs_exist_and_align() -> None:
    dim_movie = pd.read_csv(PROCESSED_DIR / "dim_movie.csv")
    dim_genre = pd.read_csv(PROCESSED_DIR / "dim_genre.csv")
    dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")
    fact = pd.read_csv(PROCESSED_DIR / "fact_movie_performance.csv")
    bridge = pd.read_csv(PROCESSED_DIR / "bridge_movie_genre.csv")

    assert len(dim_movie) == 4803
    assert len(fact) == 4803
    assert dim_movie["movie_id"].nunique() == 4803
    assert len(dim_genre) == 21
    assert len(dim_date) == 3280
    assert len(bridge) == 12188
    assert set(bridge["movie_id"]).issubset(set(dim_movie["movie_id"]))
    assert set(bridge["genre_id"]).issubset(set(dim_genre["genre_id"]))


def test_key_edge_cases_handled() -> None:
    fact = pd.read_csv(PROCESSED_DIR / "fact_movie_performance.csv")

    # Missing budget (budget == 0) must leave budget_usd NULL and flag = 1
    missing_budget = fact[fact["is_missing_budget"] == 1]
    assert len(missing_budget) == 1037
    assert missing_budget["budget_usd"].isna().all()
    assert missing_budget["profit_usd"].isna().all()

    # Zero revenue (revenue == 0) must leave revenue_usd NULL and flag = 1
    zero_rev = fact[fact["is_zero_revenue"] == 1]
    assert len(zero_rev) == 1427
    assert zero_rev["revenue_usd"].isna().all()
    assert zero_rev["profit_usd"].isna().all()

    # Unit-scale anomalies (< $1,000) excluded from valid financials & ROI
    anomalies = fact[fact["is_unit_scale_anomaly"] == 1]
    assert len(anomalies) == 44
    assert (anomalies["has_valid_financials"] == 0).all()
    assert anomalies["roi_pct"].isna().all()

    # Verified financials subset
    valid_fin = fact[fact["has_valid_financials"] == 1]
    assert len(valid_fin) == 3211
    assert valid_fin["profit_usd"].notna().all()
    assert valid_fin["roi_pct"].notna().all()


def test_multi_genre_split_weights_sum_to_one() -> None:
    bridge = pd.read_csv(PROCESSED_DIR / "bridge_movie_genre.csv")
    weight_sums = bridge.groupby("movie_id")["genre_split_weight"].sum()
    assert ((weight_sums - 1.0).abs() < 1e-4).all()
    assert (bridge.groupby("movie_id")["is_primary_genre"].sum() == 1).all()


def test_manual_three_genres_match_star_schema() -> None:
    raw_df = pd.read_csv(RAW_DIR / "tmdb_5000_movies.csv")
    genre_summary = pd.read_csv(PROCESSED_DIR / "genre_summary.csv")

    for genre in BENCHMARK_GENRES:
        manual = manual_raw_genre_check(genre, raw_df)
        star_row = genre_summary[genre_summary["genre_name"] == genre].iloc[0]
        assert manual["raw_movie_count"] == int(star_row["movie_count"])
        assert manual["raw_avg_rating_voted"] == float(star_row["avg_rating_voted"])
        assert manual["raw_total_revenue_usd"] == float(star_row["total_revenue_usd"])
        assert manual["raw_total_profit_usd"] == float(star_row["total_profit_usd"])


def test_top10_profit_movies_order_and_avatar_first() -> None:
    top10 = pd.read_csv(PROCESSED_DIR / "top10_profit_movies.csv")
    assert len(top10) == 10
    assert top10.iloc[0]["title"] == "Avatar"
    assert top10["profit_usd"].is_monotonic_decreasing


def test_sql_reconciles_with_python() -> None:
    with sqlite3.connect(":memory:") as conn:
        load_sqlite_star_schema(conn)
        result = reconcile_sql_vs_python(conn)
        assert result["status"] == "ALL_SQL_PYTHON_RECONCILED"
        assert result["genres_reconciled"] == 21
        assert result["top10_profit_reconciled"] == 10


def test_transform_idempotent_on_raw_merge() -> None:
    merged = load_and_merge_raw()
    star = transform_star_schema(merged)
    with open(PROCESSED_DIR / "dq_summary.json", encoding="utf-8") as f:
        saved_dq = json.load(f)
    assert star["dq_summary"] == saved_dq
