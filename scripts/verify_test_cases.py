"""Independent manual verification of 3 benchmark genres and key data-quality test cases."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

BENCHMARK_GENRES = ["Action", "Comedy", "Drama"]


def manual_raw_genre_check(genre_name: str, raw_df: pd.DataFrame) -> dict[str, object]:
    """Independently compute genre metrics directly from raw CSV JSON strings."""
    matched_rows = []
    for row in raw_df.itertuples(index=False):
        genres_list = json.loads(row.genres) if isinstance(row.genres, str) else []
        names = {g.get("name", "").strip() for g in genres_list}
        if genre_name in names:
            matched_rows.append(row)

    sub = pd.DataFrame(matched_rows)
    voted = sub[sub["vote_count"] > 0]
    rev_valid = sub[sub["revenue"] > 0]
    fin_valid = sub[(sub["budget"] >= 1000) & (sub["revenue"] >= 1000)]

    return {
        "genre_name": genre_name,
        "raw_movie_count": int(len(sub)),
        "raw_voted_count": int(len(voted)),
        "raw_avg_rating_voted": round(float(voted["vote_average"].mean()), 4),
        "raw_avg_rating_all": round(float(sub["vote_average"].mean()), 4),
        "raw_revenue_reporting_count": int(len(rev_valid)),
        "raw_total_revenue_usd": float(rev_valid["revenue"].sum()),
        "raw_avg_revenue_usd": round(float(rev_valid["revenue"].mean()), 2),
        "raw_valid_fin_count": int(len(fin_valid)),
        "raw_total_profit_usd": float((fin_valid["revenue"] - fin_valid["budget"]).sum()),
    }


def star_schema_genre_summary(
    dim_genre: pd.DataFrame,
    bridge: pd.DataFrame,
    fact: pd.DataFrame,
) -> pd.DataFrame:
    """Compute genre aggregates from star-schema tables using full-credit attribution."""
    joined = bridge.merge(dim_genre, on="genre_id", how="inner").merge(
        fact, on="movie_id", how="inner"
    )

    records = []
    for genre_name, grp in joined.groupby("genre_name"):
        voted = grp[grp["is_zero_votes"] == 0]
        rev = grp[grp["revenue_usd"].notna()]
        fin = grp[grp["has_valid_financials"] == 1]
        records.append(
            {
                "genre_name": genre_name,
                "movie_count": int(grp["movie_id"].nunique()),
                "voted_movie_count": int(len(voted)),
                "avg_rating_voted": round(float(voted["vote_average"].mean()), 4) if len(voted) else None,
                "avg_rating_all": round(float(grp["vote_average"].mean()), 4),
                "avg_weighted_rating": round(float(voted["weighted_rating"].mean()), 4) if len(voted) else None,
                "revenue_reporting_count": int(len(rev)),
                "total_revenue_usd": float(rev["revenue_usd"].sum()) if len(rev) else 0.0,
                "avg_revenue_usd": round(float(rev["revenue_usd"].mean()), 2) if len(rev) else 0.0,
                "valid_fin_count": int(len(fin)),
                "total_profit_usd": float(fin["profit_usd"].sum()) if len(fin) else 0.0,
                "avg_profit_usd": round(float(fin["profit_usd"].mean()), 2) if len(fin) else 0.0,
                "median_roi_pct": round(float(fin["roi_pct"].median()), 2) if len(fin) else None,
            }
        )
    return pd.DataFrame(records).sort_values("total_revenue_usd", ascending=False).reset_index(drop=True)


def main() -> None:
    raw_df = pd.read_csv(RAW_DIR / "tmdb_5000_movies.csv")
    dim_movie = pd.read_csv(PROCESSED_DIR / "dim_movie.csv")
    dim_genre = pd.read_csv(PROCESSED_DIR / "dim_genre.csv")
    bridge = pd.read_csv(PROCESSED_DIR / "bridge_movie_genre.csv")
    fact = pd.read_csv(PROCESSED_DIR / "fact_movie_performance.csv")

    genre_summary = star_schema_genre_summary(dim_genre, bridge, fact)
    genre_summary.to_csv(PROCESSED_DIR / "genre_summary.csv", index=False)

    # Verify 3 benchmark genres against raw CSV
    verifications = []
    for g in BENCHMARK_GENRES:
        manual = manual_raw_genre_check(g, raw_df)
        star_row = genre_summary[genre_summary["genre_name"] == g].iloc[0]

        assert manual["raw_movie_count"] == int(star_row["movie_count"]), f"Count mismatch for {g}"
        assert manual["raw_avg_rating_voted"] == float(star_row["avg_rating_voted"]), f"Rating mismatch for {g}"
        assert manual["raw_total_revenue_usd"] == float(star_row["total_revenue_usd"]), f"Revenue mismatch for {g}"
        assert manual["raw_total_profit_usd"] == float(star_row["total_profit_usd"]), f"Profit mismatch for {g}"

        verifications.append(
            {
                **manual,
                "star_movie_count": int(star_row["movie_count"]),
                "star_avg_rating_voted": float(star_row["avg_rating_voted"]),
                "star_total_revenue_usd": float(star_row["total_revenue_usd"]),
                "star_total_profit_usd": float(star_row["total_profit_usd"]),
                "match_status": "EXACT_MATCH",
            }
        )

    verif_df = pd.DataFrame(verifications)
    verif_df.to_csv(PROCESSED_DIR / "manual_genre_verification.csv", index=False)

    # Top 10 movies by profit
    top10 = (
        fact[fact["has_valid_financials"] == 1]
        .merge(dim_movie, on="movie_id", how="inner")
        .sort_values("profit_usd", ascending=False)
        .head(10)[
            [
                "movie_id",
                "title",
                "release_year",
                "primary_genre",
                "director_name",
                "budget_usd",
                "revenue_usd",
                "profit_usd",
                "roi_pct",
                "vote_average",
                "vote_count",
                "weighted_rating",
            ]
        ]
    )
    top10.to_csv(PROCESSED_DIR / "top10_profit_movies.csv", index=False)

    # Yearly summary
    joined_year = fact.merge(dim_movie[["movie_id", "release_year"]], on="movie_id", how="inner")
    joined_year = joined_year[joined_year["release_year"].notna()].copy()
    joined_year["release_year"] = joined_year["release_year"].astype(int)
    year_records = []
    for yr, grp in joined_year.groupby("release_year"):
        voted = grp[grp["is_zero_votes"] == 0]
        rev = grp[grp["revenue_usd"].notna()]
        fin = grp[grp["has_valid_financials"] == 1]
        year_records.append(
            {
                "release_year": int(yr),
                "movie_count": int(len(grp)),
                "avg_rating_voted": round(float(voted["vote_average"].mean()), 4) if len(voted) else None,
                "total_revenue_usd": float(rev["revenue_usd"].sum()) if len(rev) else 0.0,
                "avg_revenue_usd": round(float(rev["revenue_usd"].mean()), 2) if len(rev) else 0.0,
                "total_profit_usd": float(fin["profit_usd"].sum()) if len(fin) else 0.0,
                "valid_fin_count": int(len(fin)),
            }
        )
    year_summary = pd.DataFrame(year_records).sort_values("release_year").reset_index(drop=True)
    year_summary.to_csv(PROCESSED_DIR / "year_summary.csv", index=False)

    print("Manual 3-genre verification PASSED:")
    print(verif_df[["genre_name", "raw_movie_count", "raw_avg_rating_voted", "raw_total_revenue_usd", "match_status"]].to_string(index=False))
    print("\nTop 10 Movies by Profit:")
    print(top10[["title", "release_year", "primary_genre", "profit_usd", "vote_average"]].to_string(index=False))


if __name__ == "__main__":
    main()
