"""ETL pipeline: clean, merge, and model TMDB 5000 movies & credits into a star schema."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

MIN_VALID_USD = 1000.0
BAYESIAN_MIN_VOTES = 500.0


def safe_json_list(raw_value: Any) -> list[dict[str, Any]]:
    """Parse a JSON-encoded list column safely, returning an empty list on invalid input."""
    if pd.isna(raw_value) or not isinstance(raw_value, str) or not raw_value.strip():
        return []
    try:
        parsed = json.loads(raw_value)
        return parsed if isinstance(parsed, list) else []
    except json.JSONDecodeError:
        return []


def extract_first_name(items: list[dict[str, Any]], default: str = "Unspecified") -> str:
    """Return the first non-empty 'name' entry from a parsed TMDB JSON list."""
    for item in items:
        name = str(item.get("name", "")).strip()
        if name:
            return name
    return default


def extract_director(crew_items: list[dict[str, Any]]) -> str:
    """Extract the primary Director name from a movie's parsed crew JSON list."""
    for member in crew_items:
        if str(member.get("job", "")).strip() == "Director":
            name = str(member.get("name", "")).strip()
            if name:
                return name
    return "Unknown"


def extract_lead_actor(cast_items: list[dict[str, Any]]) -> str:
    """Extract the top-billed lead actor from a movie's parsed cast JSON list."""
    if not cast_items:
        return "Unknown"
    sorted_cast = sorted(cast_items, key=lambda x: x.get("order", 9999))
    name = str(sorted_cast[0].get("name", "")).strip()
    return name if name else "Unknown"


def build_decade_label(year_val: float | int | None) -> str | None:
    """Convert a numeric release year into a decade label such as '2010s'."""
    if pd.isna(year_val):
        return None
    decade_start = (int(year_val) // 10) * 10
    return f"{decade_start}s"


def load_and_merge_raw() -> pd.DataFrame:
    """Load movies and credits CSVs, verify 1:1 movie_id alignment, and merge them."""
    movies_path = RAW_DIR / "tmdb_5000_movies.csv"
    credits_path = RAW_DIR / "tmdb_5000_credits.csv"

    movies_df = pd.read_csv(movies_path)
    credits_df = pd.read_csv(credits_path)

    if movies_df["id"].nunique() != len(movies_df):
        raise ValueError("Duplicate movie IDs detected in tmdb_5000_movies.csv")
    if credits_df["movie_id"].nunique() != len(credits_df):
        raise ValueError("Duplicate movie_ids detected in tmdb_5000_credits.csv")

    merged = movies_df.merge(
        credits_df.rename(columns={"title": "credits_title"}),
        left_on="id",
        right_on="movie_id",
        how="inner",
        validate="one_to_one",
    )
    if len(merged) != len(movies_df):
        raise ValueError(
            f"Merge row count mismatch: movies={len(movies_df)}, merged={len(merged)}"
        )
    return merged


def transform_star_schema(df: pd.DataFrame) -> dict[str, Any]:
    """Transform merged TMDB dataframe into normalized star-schema tables and audit metrics."""
    work = df.copy()

    # Parse dates cleanly
    release_dt = pd.to_datetime(work["release_date"], errors="coerce")
    work["release_date_dt"] = release_dt
    work["release_date_str"] = release_dt.dt.strftime("%Y-%m-%d")
    work["date_key"] = release_dt.dt.strftime("%Y%m%d").astype("float").astype("Int64")
    work["release_year"] = release_dt.dt.year.astype("Int64")
    work["release_month"] = release_dt.dt.month.astype("Int64")
    work["decade"] = work["release_year"].apply(build_decade_label)

    # Parse nested JSON columns
    parsed_genres = work["genres"].apply(safe_json_list)
    parsed_countries = work["production_countries"].apply(safe_json_list)
    parsed_companies = work["production_companies"].apply(safe_json_list)
    parsed_crew = work["crew"].apply(safe_json_list)
    parsed_cast = work["cast"].apply(safe_json_list)

    work["genre_names"] = parsed_genres.apply(
        lambda items: [str(g.get("name", "")).strip() for g in items if str(g.get("name", "")).strip()]
    )
    work["has_missing_genres"] = (work["genre_names"].apply(len) == 0).astype(int)
    work["genre_names_norm"] = work["genre_names"].apply(
        lambda gl: gl if len(gl) > 0 else ["Unspecified"]
    )
    work["primary_genre"] = work["genre_names_norm"].apply(lambda gl: gl[0])
    work["genre_count"] = work["genre_names_norm"].apply(len)

    work["production_country"] = parsed_countries.apply(extract_first_name)
    work["production_company"] = parsed_companies.apply(extract_first_name)
    work["director_name"] = parsed_crew.apply(extract_director)
    work["top_lead_actor"] = parsed_cast.apply(extract_lead_actor)

    # Financials and explicit data-quality flags
    work["raw_budget_usd"] = pd.to_numeric(work["budget"], errors="coerce").fillna(0.0)
    work["raw_revenue_usd"] = pd.to_numeric(work["revenue"], errors="coerce").fillna(0.0)
    work["is_missing_budget"] = (work["raw_budget_usd"] <= 0).astype(int)
    work["is_zero_revenue"] = (work["raw_revenue_usd"] <= 0).astype(int)
    work["is_unit_scale_anomaly"] = (
        ((work["raw_budget_usd"] > 0) & (work["raw_budget_usd"] < MIN_VALID_USD))
        | ((work["raw_revenue_usd"] > 0) & (work["raw_revenue_usd"] < MIN_VALID_USD))
    ).astype(int)
    work["has_valid_financials"] = (
        (work["raw_budget_usd"] >= MIN_VALID_USD)
        & (work["raw_revenue_usd"] >= MIN_VALID_USD)
    ).astype(int)

    work["budget_usd"] = np.where(work["raw_budget_usd"] > 0, work["raw_budget_usd"], np.nan)
    work["revenue_usd"] = np.where(work["raw_revenue_usd"] > 0, work["raw_revenue_usd"], np.nan)
    work["profit_usd"] = np.where(
        work["has_valid_financials"] == 1,
        work["raw_revenue_usd"] - work["raw_budget_usd"],
        np.nan,
    )
    work["roi_pct"] = np.where(
        work["has_valid_financials"] == 1,
        ((work["raw_revenue_usd"] - work["raw_budget_usd"]) / work["raw_budget_usd"]) * 100.0,
        np.nan,
    )

    # Ratings & IMDb-style Bayesian weighted rating
    work["vote_average"] = pd.to_numeric(work["vote_average"], errors="coerce")
    work["vote_count"] = pd.to_numeric(work["vote_count"], errors="coerce").fillna(0).astype(int)
    work["is_zero_votes"] = (work["vote_count"] == 0).astype(int)
    catalog_mean_rating = float(work.loc[work["vote_count"] > 0, "vote_average"].mean())
    work["weighted_rating"] = np.where(
        work["vote_count"] > 0,
        (work["vote_count"] / (work["vote_count"] + BAYESIAN_MIN_VOTES)) * work["vote_average"]
        + (BAYESIAN_MIN_VOTES / (work["vote_count"] + BAYESIAN_MIN_VOTES)) * catalog_mean_rating,
        np.nan,
    )
    work["popularity_score"] = pd.to_numeric(work["popularity"], errors="coerce")
    work["runtime_min"] = pd.to_numeric(work["runtime"], errors="coerce")

    # 1. DIM_MOVIE
    dim_movie = (
        work[
            [
                "id",
                "title",
                "original_title",
                "original_language",
                "release_date_str",
                "release_year",
                "release_month",
                "decade",
                "runtime_min",
                "status",
                "primary_genre",
                "genre_count",
                "director_name",
                "top_lead_actor",
                "production_country",
                "production_company",
            ]
        ]
        .rename(columns={"id": "movie_id", "release_date_str": "release_date"})
        .sort_values("movie_id")
        .reset_index(drop=True)
    )

    # 2. DIM_DATE
    valid_dates = work.loc[work["release_date_dt"].notna(), ["date_key", "release_date_dt"]].drop_duplicates()
    dim_date = pd.DataFrame(
        {
            "date_key": valid_dates["date_key"].astype(int),
            "full_date": valid_dates["release_date_dt"].dt.strftime("%Y-%m-%d"),
            "year_num": valid_dates["release_date_dt"].dt.year.astype(int),
            "quarter_num": valid_dates["release_date_dt"].dt.quarter.astype(int),
            "quarter_label": (
                valid_dates["release_date_dt"].dt.year.astype(str)
                + "-Q"
                + valid_dates["release_date_dt"].dt.quarter.astype(str)
            ),
            "month_num": valid_dates["release_date_dt"].dt.month.astype(int),
            "month_name": valid_dates["release_date_dt"].dt.strftime("%B"),
            "decade": valid_dates["release_date_dt"].dt.year.apply(build_decade_label),
        }
    ).sort_values("date_key").reset_index(drop=True)

    # 3. DIM_GENRE & 4. BRIDGE_MOVIE_GENRE
    unique_genres = sorted({g for gl in work["genre_names_norm"] for g in gl})
    dim_genre = pd.DataFrame(
        {"genre_id": range(1, len(unique_genres) + 1), "genre_name": unique_genres}
    )
    genre_id_map = dict(zip(dim_genre["genre_name"], dim_genre["genre_id"]))

    bridge_rows: list[dict[str, Any]] = []
    for row in work[["id", "genre_names_norm"]].itertuples(index=False):
        movie_id = int(row.id)
        genres_for_movie = row.genre_names_norm
        # Deduplicate preserving order if any duplicate genre exists inside JSON
        seen: set[str] = set()
        dedup_genres: list[str] = []
        for g in genres_for_movie:
            if g not in seen:
                seen.add(g)
                dedup_genres.append(g)
        split_w = round(1.0 / len(dedup_genres), 6)
        for pos, g_name in enumerate(dedup_genres, start=1):
            bridge_rows.append(
                {
                    "movie_id": movie_id,
                    "genre_id": int(genre_id_map[g_name]),
                    "genre_position": pos,
                    "is_primary_genre": 1 if pos == 1 else 0,
                    "genre_split_weight": split_w,
                }
            )
    bridge_movie_genre = pd.DataFrame(bridge_rows).sort_values(["movie_id", "genre_position"]).reset_index(drop=True)

    # 5. FACT_MOVIE_PERFORMANCE
    fact_movie = (
        work[
            [
                "id",
                "date_key",
                "raw_budget_usd",
                "raw_revenue_usd",
                "budget_usd",
                "revenue_usd",
                "profit_usd",
                "roi_pct",
                "vote_average",
                "vote_count",
                "weighted_rating",
                "popularity_score",
                "is_missing_budget",
                "is_zero_revenue",
                "is_unit_scale_anomaly",
                "has_valid_financials",
                "is_zero_votes",
                "has_missing_genres",
            ]
        ]
        .rename(columns={"id": "movie_id"})
        .sort_values("movie_id")
        .reset_index(drop=True)
    )
    fact_movie["weighted_rating"] = fact_movie["weighted_rating"].round(4)
    fact_movie["roi_pct"] = fact_movie["roi_pct"].round(2)
    fact_movie["popularity_score"] = fact_movie["popularity_score"].round(4)

    # Data quality summary & reconciliation metrics
    dq_summary = {
        "total_movies_raw": int(len(df)),
        "total_movies_dim": int(len(dim_movie)),
        "total_fact_rows": int(len(fact_movie)),
        "total_genres_dim": int(len(dim_genre)),
        "total_bridge_rows": int(len(bridge_movie_genre)),
        "total_dates_dim": int(len(dim_date)),
        "duplicate_titles_count": int(work["title"].duplicated().sum()),
        "credits_title_mismatches": int((work["title"] != work["credits_title"]).sum()),
        "missing_release_date_count": int(work["release_date_dt"].isna().sum()),
        "missing_runtime_count": int(work["runtime_min"].isna().sum()),
        "missing_budget_count": int(fact_movie["is_missing_budget"].sum()),
        "zero_revenue_count": int(fact_movie["is_zero_revenue"].sum()),
        "unit_scale_anomaly_count": int(fact_movie["is_unit_scale_anomaly"].sum()),
        "valid_financials_count": int(fact_movie["has_valid_financials"].sum()),
        "zero_votes_count": int(fact_movie["is_zero_votes"].sum()),
        "missing_genres_count": int(fact_movie["has_missing_genres"].sum()),
        "multi_genre_movies_count": int((dim_movie["genre_count"] > 1).sum()),
        "max_genres_per_movie": int(dim_movie["genre_count"].max()),
        "avg_genres_per_movie": round(float(work["genre_names"].apply(len).mean()), 4),
        "catalog_mean_rating_voted": round(catalog_mean_rating, 4),
        "bayesian_m_threshold": int(BAYESIAN_MIN_VOTES),
        "total_valid_revenue_usd": float(fact_movie["revenue_usd"].sum()),
        "total_valid_budget_usd": float(fact_movie["budget_usd"].sum()),
        "total_verified_profit_usd": float(fact_movie["profit_usd"].sum()),
    }

    return {
        "dim_movie": dim_movie,
        "dim_genre": dim_genre,
        "dim_date": dim_date,
        "bridge_movie_genre": bridge_movie_genre,
        "fact_movie_performance": fact_movie,
        "dq_summary": dq_summary,
    }


def write_outputs(outputs: dict[str, Any]) -> None:
    """Persist processed star-schema CSVs and DQ JSON summary."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for name in ["dim_movie", "dim_genre", "dim_date", "bridge_movie_genre", "fact_movie_performance"]:
        outputs[name].to_csv(PROCESSED_DIR / f"{name}.csv", index=False)

    with open(PROCESSED_DIR / "dq_summary.json", "w", encoding="utf-8") as f:
        json.dump(outputs["dq_summary"], f, indent=2)


def main() -> None:
    merged = load_and_merge_raw()
    outputs = transform_star_schema(merged)
    write_outputs(outputs)
    print("ETL complete. Summary:")
    print(json.dumps(outputs["dq_summary"], indent=2))


if __name__ == "__main__":
    main()
