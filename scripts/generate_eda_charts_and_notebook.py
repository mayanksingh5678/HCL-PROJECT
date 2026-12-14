"""Generate publication-quality EDA charts and an executable Jupyter notebook."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import nbformat as nbf
import pandas as pd
import seaborn as sns


ROOT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
CHARTS_DIR = ROOT_DIR / "docs" / "charts"
NOTEBOOKS_DIR = ROOT_DIR / "notebooks"


def build_charts() -> dict[str, float]:
    """Create static PNG charts from processed star-schema CSVs and return key insights."""
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", palette="deep")

    genre_df = pd.read_csv(PROCESSED_DIR / "genre_summary.csv")
    year_df = pd.read_csv(PROCESSED_DIR / "year_summary.csv")
    top10_df = pd.read_csv(PROCESSED_DIR / "top10_profit_movies.csv")
    fact_df = pd.read_csv(PROCESSED_DIR / "fact_movie_performance.csv")

    # 1. Genre Revenue vs Average Rating (excluding Unspecified for main visual)
    g_plot = genre_df[genre_df["genre_name"] != "Unspecified"].sort_values("total_revenue_usd", ascending=True)
    fig, ax1 = plt.subplots(figsize=(11, 7))
    bars = ax1.barh(g_plot["genre_name"], g_plot["total_revenue_usd"] / 1e9, color="#1f4e78", alpha=0.88)
    ax1.set_xlabel("Total Box-Office Revenue (USD Billions, Full-Credit Attribution)")
    ax1.set_title("Box-Office Revenue vs. Average Rating by Genre (TMDB 5000)")
    for bar, rating in zip(bars, g_plot["avg_rating_voted"]):
        ax1.text(
            bar.get_width() + 1.5,
            bar.get_y() + bar.get_height() / 2,
            f"${bar.get_width():.1f}B | Rating {rating:.2f}",
            va="center",
            fontsize=8.5,
            color="#222222",
        )
    ax1.set_xlim(0, g_plot["total_revenue_usd"].max() / 1e9 * 1.24)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "genre_revenue_and_rating.png", dpi=160)
    plt.close(fig)

    # 2. Top 10 Movies by Net Profit
    t_plot = top10_df.sort_values("profit_usd", ascending=True)
    fig, ax = plt.subplots(figsize=(11, 6))
    bars = ax.barh(t_plot["title"], t_plot["profit_usd"] / 1e9, color="#0f766e")
    ax.set_xlabel("Net Profit (USD Billions)")
    ax.set_title("Top 10 Most Profitable Movies (Verified Financials: Budget & Revenue >= $1,000)")
    for bar, rating, yr in zip(bars, t_plot["vote_average"], t_plot["release_year"]):
        ax.text(
            bar.get_width() + 0.03,
            bar.get_y() + bar.get_height() / 2,
            f"${bar.get_width():.2f}B ({int(yr)}, Rating {rating:.1f})",
            va="center",
            fontsize=8.5,
        )
    ax.set_xlim(0, t_plot["profit_usd"].max() / 1e9 * 1.24)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "top10_movies_by_profit.png", dpi=160)
    plt.close(fig)

    # 3. Release Year Trend (1980 - 2016 where volume is dense)
    y_plot = year_df[(year_df["release_year"] >= 1980) & (year_df["release_year"] <= 2016)]
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    ax1.bar(y_plot["release_year"], y_plot["total_revenue_usd"] / 1e9, color="#60a5fa", alpha=0.75, label="Total Revenue ($B)")
    ax1.set_ylabel("Total Box-Office Revenue (USD Billions)", color="#1d4ed8")
    ax1.set_xlabel("Release Year")
    ax1.set_title("Annual Box-Office Revenue and Average Audience Rating (1980–2016)")

    ax2 = ax1.twinx()
    ax2.plot(y_plot["release_year"], y_plot["avg_rating_voted"], color="#b91c1c", marker="o", linewidth=2, markersize=4, label="Avg Rating")
    ax2.set_ylabel("Average Rating (Vote Count > 0)", color="#b91c1c")
    ax2.set_ylim(5.0, 8.0)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "yearly_revenue_and_rating_trend.png", dpi=160)
    plt.close(fig)

    # 4. Budget vs Revenue & Rating vs Revenue Scatter
    fin = fact_df[(fact_df["has_valid_financials"] == 1) & (fact_df["is_zero_votes"] == 0)].copy()
    corr_budget_rev = float(fin["budget_usd"].corr(fin["revenue_usd"]))
    corr_rating_rev = float(fin["vote_average"].corr(fin["revenue_usd"]))
    corr_votes_rev = float(fin["vote_count"].corr(fin["revenue_usd"]))

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    sns.regplot(
        data=fin,
        x=fin["budget_usd"] / 1e6,
        y=fin["revenue_usd"] / 1e6,
        scatter_kws={"alpha": 0.35, "s": 22, "color": "#2563eb"},
        line_kws={"color": "#dc2626"},
        ax=axes[0],
    )
    axes[0].set_title(f"Budget vs. Revenue (r = {corr_budget_rev:.2f})")
    axes[0].set_xlabel("Budget ($ Millions)")
    axes[0].set_ylabel("Revenue ($ Millions)")

    sns.regplot(
        data=fin,
        x="vote_average",
        y=fin["revenue_usd"] / 1e6,
        scatter_kws={"alpha": 0.35, "s": 22, "color": "#059669"},
        line_kws={"color": "#dc2626"},
        ax=axes[1],
    )
    axes[1].set_title(f"Rating vs. Revenue (r = {corr_rating_rev:.2f})")
    axes[1].set_xlabel("Vote Average (0–10)")
    axes[1].set_ylabel("Revenue ($ Millions)")

    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "correlations_budget_rating_revenue.png", dpi=160)
    plt.close(fig)

    return {
        "corr_budget_revenue": round(corr_budget_rev, 4),
        "corr_rating_revenue": round(corr_rating_rev, 4),
        "corr_votes_revenue": round(corr_votes_rev, 4),
        "profitable_rate_pct": round(float((fin["profit_usd"] > 0).mean() * 100), 2),
        "median_roi_pct": round(float(fin["roi_pct"].median()), 2),
        "mean_roi_pct": round(float(fin["roi_pct"].mean()), 2),
    }


def build_notebook() -> None:
    """Create a clean, structured EDA & ETL verification Jupyter notebook."""
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    nb = nbf.v4.new_notebook()

    nb["cells"] = [
        nbf.v4.new_markdown_cell(
            "# Movie Ratings and Box-Office Analysis (TMDB 5000)\n"
            "This notebook walks through raw data loading, merging `tmdb_5000_movies.csv` with "
            "`tmdb_5000_credits.csv`, handling missing budgets/zero revenues/multi-genre arrays, "
            "and inspecting genre, yearly, and profitability trends."
        ),
        nbf.v4.new_code_cell(
            "import json\n"
            "from pathlib import Path\n"
            "import pandas as pd\n"
            "import matplotlib.pyplot as plt\n"
            "import seaborn as sns\n\n"
            "from scripts.clean_and_transform import load_and_merge_raw, transform_star_schema\n\n"
            "merged_df = load_and_merge_raw()\n"
            "star = transform_star_schema(merged_df)\n"
            "print('Merged rows:', len(merged_df))\n"
            "print(json.dumps(star['dq_summary'], indent=2))"
        ),
        nbf.v4.new_markdown_cell(
            "## 1. Key Test Cases Audit\n"
            "- **Missing Budget (`budget = 0`)**: 1,037 movies\n"
            "- **Zero Revenue (`revenue = 0`)**: 1,427 movies\n"
            "- **Unit-Scale Anomalies (`0 < amount < $1,000`)**: 44 movies\n"
            "- **Multiple Genres per Movie**: 3,875 movies (avg 2.53 genres, max 7)"
        ),
        nbf.v4.new_code_cell(
            "fact = star['fact_movie_performance']\n"
            "dim_movie = star['dim_movie']\n"
            "dim_genre = star['dim_genre']\n"
            "bridge = star['bridge_movie_genre']\n\n"
            "genre_agg = (\n"
            "    bridge.merge(dim_genre, on='genre_id')\n"
            "    .merge(fact, on='movie_id')\n"
            "    .groupby('genre_name', as_index=False)\n"
            "    .agg(\n"
            "        movies=('movie_id', 'nunique'),\n"
            "        avg_rating=('vote_average', 'mean'),\n"
            "        total_revenue_usd=('revenue_usd', 'sum'),\n"
            "        total_profit_usd=('profit_usd', 'sum'),\n"
            "    )\n"
            "    .sort_values('total_revenue_usd', ascending=False)\n"
            ")\n"
            "genre_agg.head(10)"
        ),
        nbf.v4.new_code_cell(
            "top10_profit = (\n"
            "    fact[fact['has_valid_financials'] == 1]\n"
            "    .merge(dim_movie, on='movie_id')\n"
            "    .sort_values('profit_usd', ascending=False)\n"
            "    .head(10)[['title', 'release_year', 'primary_genre', 'budget_usd', 'revenue_usd', 'profit_usd', 'vote_average']]\n"
            ")\n"
            "top10_profit"
        ),
        nbf.v4.new_code_cell(
            "fin = fact[(fact['has_valid_financials'] == 1) & (fact['is_zero_votes'] == 0)]\n"
            "print('Budget vs Revenue r =', round(fin['budget_usd'].corr(fin['revenue_usd']), 4))\n"
            "print('Rating vs Revenue r =', round(fin['vote_average'].corr(fin['revenue_usd']), 4))\n"
            "print('Vote Count vs Revenue r =', round(fin['vote_count'].corr(fin['revenue_usd']), 4))"
        ),
    ]

    with open(NOTEBOOKS_DIR / "movie_analysis_eda.ipynb", "w", encoding="utf-8") as f:
        nbf.write(nb, f)


def main() -> None:
    metrics = build_charts()
    build_notebook()
    with open(PROCESSED_DIR / "insight_metrics.json", "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print("Generated charts and notebook. Metrics:", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
