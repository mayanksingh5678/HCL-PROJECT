"""Build a self-contained, offline-capable interactive BI dashboard (dashboard/index.html)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DASHBOARD_DIR = ROOT_DIR / "dashboard"


def build_payload() -> dict[str, object]:
    """Assemble compact movie + genre bridge JSON payload from processed star-schema CSVs."""
    dim_movie = pd.read_csv(PROCESSED_DIR / "dim_movie.csv")
    dim_genre = pd.read_csv(PROCESSED_DIR / "dim_genre.csv")
    bridge = pd.read_csv(PROCESSED_DIR / "bridge_movie_genre.csv")
    fact = pd.read_csv(PROCESSED_DIR / "fact_movie_performance.csv")
    with open(PROCESSED_DIR / "dq_summary.json", encoding="utf-8") as f:
        dq_summary = json.load(f)

    genre_map = dict(zip(dim_genre["genre_id"], dim_genre["genre_name"]))
    movie_genres = (
        bridge.sort_values("genre_position")
        .assign(genre_name=lambda d: d["genre_id"].map(genre_map))
        .groupby("movie_id")["genre_name"]
        .apply(list)
        .to_dict()
    )

    merged = dim_movie.merge(fact, on="movie_id", how="inner")
    movies_payload = []
    for row in merged.itertuples(index=False):
        yr = None if pd.isna(row.release_year) else int(row.release_year)
        movies_payload.append(
            {
                "id": int(row.movie_id),
                "t": str(row.title),
                "y": yr,
                "dec": None if pd.isna(row.decade) else str(row.decade),
                "pg": str(row.primary_genre),
                "gs": movie_genres.get(int(row.movie_id), [str(row.primary_genre)]),
                "dir": None if pd.isna(row.director_name) else str(row.director_name),
                "b": None if pd.isna(row.budget_usd) else round(float(row.budget_usd), 0),
                "r": None if pd.isna(row.revenue_usd) else round(float(row.revenue_usd), 0),
                "p": None if pd.isna(row.profit_usd) else round(float(row.profit_usd), 0),
                "roi": None if pd.isna(row.roi_pct) else round(float(row.roi_pct), 1),
                "va": None if pd.isna(row.vote_average) else round(float(row.vote_average), 2),
                "vc": int(row.vote_count),
                "wr": None if pd.isna(row.weighted_rating) else round(float(row.weighted_rating), 2),
                "vf": int(row.has_valid_financials),
                "mb": int(row.is_missing_budget),
                "zr": int(row.is_zero_revenue),
                "ua": int(row.is_unit_scale_anomaly),
                "zv": int(row.is_zero_votes),
            }
        )

    genres_list = sorted(dim_genre["genre_name"].tolist())
    decades_list = sorted([d for d in dim_movie["decade"].dropna().unique().tolist()])

    return {
        "movies": movies_payload,
        "genres": genres_list,
        "decades": decades_list,
        "dq": dq_summary,
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Movie Ratings & Box-Office Analysis — Interactive BI Dashboard</title>
  <style>
    :root {
      --bg: #f3f5f9;
      --card: #ffffff;
      --navy: #1f4e78;
      --navy-dark: #143352;
      --teal: #0f766e;
      --amber: #d97706;
      --red: #b91c1c;
      --text: #1e293b;
      --muted: #64748b;
      --border: #e2e8f0;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
    }
    header {
      background: linear-gradient(120deg, var(--navy-dark), var(--navy));
      color: #fff;
      padding: 18px 28px;
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.12);
    }
    header h1 { margin: 0; font-size: 1.35rem; font-weight: 700; }
    header p { margin: 4px 0 0; font-size: 0.85rem; color: #cbd5e1; }
    .badge-pill {
      background: rgba(255,255,255,0.14);
      border: 1px solid rgba(255,255,255,0.25);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.78rem;
      color: #f8fafc;
    }
    .container { max-width: 1440px; margin: 0 auto; padding: 18px 22px 40px; }

    /* Slicers Bar */
    .slicers {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px 18px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 12px;
      align-items: end;
      margin-bottom: 18px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .slicer-group label {
      display: block;
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--muted);
      margin-bottom: 5px;
    }
    .slicer-group select, .slicer-group input {
      width: 100%;
      padding: 7px 10px;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      font-size: 0.88rem;
      background: #fff;
      color: var(--text);
    }
    .btn-reset {
      background: var(--navy);
      color: #fff;
      border: none;
      border-radius: 6px;
      padding: 8px 14px;
      font-size: 0.86rem;
      font-weight: 600;
      cursor: pointer;
    }
    .btn-reset:hover { background: var(--navy-dark); }

    /* KPI Grid */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 14px;
      margin-bottom: 18px;
    }
    .kpi-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-top: 4px solid var(--navy);
      border-radius: 10px;
      padding: 14px 16px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .kpi-card.teal { border-top-color: var(--teal); }
    .kpi-card.amber { border-top-color: var(--amber); }
    .kpi-label { font-size: 0.78rem; color: var(--muted); font-weight: 600; text-transform: uppercase; }
    .kpi-val { font-size: 1.55rem; font-weight: 700; margin: 6px 0 3px; color: var(--text); }
    .kpi-sub { font-size: 0.78rem; color: var(--muted); }

    /* Charts Grid */
    .grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 16px;
      margin-bottom: 18px;
    }
    @media (max-width: 1024px) { .grid-2 { grid-template-columns: 1fr; } }
    .panel {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px 18px;
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }
    .panel-header {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 10px;
      gap: 10px;
    }
    .panel-title { font-size: 1rem; font-weight: 700; margin: 0; }
    .panel-sub { font-size: 0.78rem; color: var(--muted); }

    /* Bar Rows */
    .bar-list { display: flex; flex-direction: column; gap: 7px; max-height: 410px; overflow-y: auto; padding-right: 4px; }
    .bar-row {
      display: grid;
      grid-template-columns: 155px 1fr 130px;
      align-items: center;
      gap: 10px;
      font-size: 0.83rem;
      cursor: pointer;
      padding: 3px 4px;
      border-radius: 5px;
    }
    .bar-row:hover { background: #f1f5f9; }
    .bar-row.active { background: #e0f2fe; font-weight: 600; }
    .bar-label { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .bar-track { background: #e2e8f0; height: 14px; border-radius: 999px; overflow: hidden; }
    .bar-fill { height: 100%; background: var(--navy); border-radius: 999px; transition: width 0.25s; }
    .bar-fill.teal { background: var(--teal); }
    .bar-metric { text-align: right; font-variant-numeric: tabular-nums; color: #334155; font-size: 0.8rem; }

    /* SVG Charts */
    svg.chart-svg { width: 100%; height: 320px; display: block; }

    /* Table */
    .table-controls {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
    }
    .table-controls input {
      padding: 7px 11px;
      border: 1px solid #cbd5e1;
      border-radius: 6px;
      min-width: 260px;
      font-size: 0.86rem;
    }
    .table-wrap { overflow-x: auto; max-height: 430px; overflow-y: auto; border: 1px solid var(--border); border-radius: 8px; }
    table { width: 100%; border-collapse: collapse; font-size: 0.83rem; }
    th, td { padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }
    th {
      background: #f8fafc;
      position: sticky;
      top: 0;
      z-index: 1;
      font-weight: 600;
      color: #334155;
      cursor: pointer;
      user-select: none;
    }
    th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
    tr:hover td { background: #f8fafc; }
    .dq-tag {
      display: inline-block;
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 0.72rem;
      font-weight: 600;
      margin-right: 3px;
    }
    .dq-ok { background: #dcfce7; color: #166534; }
    .dq-warn { background: #fef3c7; color: #92400e; }
    .dq-bad { background: #fee2e2; color: #991b1b; }
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Movie Ratings & Box-Office Analysis</h1>
      <p>TMDB 5000 Star Schema • Python ETL + Oracle SQL Model + Interactive BI Preview</p>
    </div>
    <div class="badge-pill" id="activeScopeBadge">Loading dataset...</div>
  </header>

  <div class="container">
    <!-- Slicers -->
    <section class="slicers">
      <div class="slicer-group">
        <label for="genreFilter">Genre Slicer (Click bar or select)</label>
        <select id="genreFilter"><option value="ALL">All Genres (4,803 movies)</option></select>
      </div>
      <div class="slicer-group">
        <label for="decadeFilter">Decade Slicer</label>
        <select id="decadeFilter"><option value="ALL">All Decades</option></select>
      </div>
      <div class="slicer-group">
        <label for="attributionMode">Multi-Genre Rule</label>
        <select id="attributionMode">
          <option value="full">Full-Credit Attribution</option>
          <option value="primary">Primary Genre Only</option>
        </select>
      </div>
      <div class="slicer-group">
        <label for="financialScope">Financial Quality Filter</label>
        <select id="financialScope">
          <option value="all">All Titles (with DQ flags)</option>
          <option value="valid">Verified Financials Only (&gt;= $1K)</option>
        </select>
      </div>
      <div class="slicer-group">
        <label for="minVotesFilter">Min Vote Count</label>
        <input id="minVotesFilter" type="number" value="0" min="0" step="50" />
      </div>
      <div class="slicer-group">
        <button class="btn-reset" id="resetBtn">Reset Filters</button>
      </div>
    </section>

    <!-- KPI Cards -->
    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-label">Total Movies</div>
        <div class="kpi-val" id="kpiMovies">-</div>
        <div class="kpi-sub" id="kpiMoviesSub">-</div>
      </div>
      <div class="kpi-card teal">
        <div class="kpi-label">Total Box-Office Revenue</div>
        <div class="kpi-val" id="kpiRevenue">-</div>
        <div class="kpi-sub" id="kpiRevenueSub">-</div>
      </div>
      <div class="kpi-card teal">
        <div class="kpi-label">Verified Net Profit</div>
        <div class="kpi-val" id="kpiProfit">-</div>
        <div class="kpi-sub" id="kpiProfitSub">-</div>
      </div>
      <div class="kpi-card amber">
        <div class="kpi-label">Average Rating (Voted)</div>
        <div class="kpi-val" id="kpiRating">-</div>
        <div class="kpi-sub" id="kpiRatingSub">-</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Median ROI (%)</div>
        <div class="kpi-val" id="kpiRoi">-</div>
        <div class="kpi-sub" id="kpiRoiSub">-</div>
      </div>
    </section>

    <!-- Charts Row 1 -->
    <section class="grid-2">
      <div class="panel">
        <div class="panel-header">
          <h2 class="panel-title">Box-Office Revenue & Avg Rating by Genre</h2>
          <span class="panel-sub">Click any genre to drill down / filter</span>
        </div>
        <div class="bar-list" id="genreBars"></div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <h2 class="panel-title">Top 10 Movies by Net Profit</h2>
          <span class="panel-sub">Verified financials (budget &amp; revenue &ge; $1,000)</span>
        </div>
        <div class="bar-list" id="top10Bars"></div>
      </div>
    </section>

    <!-- Charts Row 2 -->
    <section class="grid-2">
      <div class="panel">
        <div class="panel-header">
          <h2 class="panel-title">Annual Revenue ($B) & Average Rating Trend</h2>
          <span class="panel-sub" id="trendSub">Release years with box-office activity</span>
        </div>
        <svg id="yearTrendSvg" class="chart-svg" viewBox="0 0 640 300"></svg>
      </div>

      <div class="panel">
        <div class="panel-header">
          <h2 class="panel-title">Rating vs. Box-Office Revenue (Sampled Top 400 by Votes)</h2>
          <span class="panel-sub" id="scatterSub">Budget &amp; vote count drive gross more strongly than rating alone</span>
        </div>
        <svg id="scatterSvg" class="chart-svg" viewBox="0 0 640 300"></svg>
      </div>
    </section>

    <!-- Detail Table -->
    <section class="panel">
      <div class="table-controls">
        <div>
          <h2 class="panel-title">Movie Explorer & Data-Quality Audit</h2>
          <span class="panel-sub" id="tableCountLabel">Showing top 100 matching rows</span>
        </div>
        <input type="text" id="searchBox" placeholder="Search title, director, or genre..." />
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th data-sort="t">Title</th>
              <th data-sort="y" class="num">Year</th>
              <th data-sort="pg">Primary Genre</th>
              <th data-sort="dir">Director</th>
              <th data-sort="b" class="num">Budget</th>
              <th data-sort="r" class="num">Revenue</th>
              <th data-sort="p" class="num">Net Profit</th>
              <th data-sort="roi" class="num">ROI %</th>
              <th data-sort="va" class="num">Rating</th>
              <th>Data Quality</th>
            </tr>
          </thead>
          <tbody id="movieTableBody"></tbody>
        </table>
      </div>
    </section>
  </div>

  <script>
    const PAYLOAD = __PAYLOAD_JSON__;
    const MOVIES = PAYLOAD.movies;

    const genreSelect = document.getElementById("genreFilter");
    const decadeSelect = document.getElementById("decadeFilter");
    const attrSelect = document.getElementById("attributionMode");
    const finSelect = document.getElementById("financialScope");
    const minVotesInput = document.getElementById("minVotesFilter");
    const searchBox = document.getElementById("searchBox");

    let sortCol = "p";
    let sortAsc = false;

    PAYLOAD.genres.forEach(g => {
      const opt = document.createElement("option");
      opt.value = g;
      opt.textContent = g;
      genreSelect.appendChild(opt);
    });
    PAYLOAD.decades.forEach(d => {
      const opt = document.createElement("option");
      opt.value = d;
      opt.textContent = d;
      decadeSelect.appendChild(opt);
    });

    function fmtUsd(val) {
      if (val === null || val === undefined || Number.isNaN(val)) return "—";
      const abs = Math.abs(val);
      const sign = val < 0 ? "-" : "";
      if (abs >= 1e9) return `${sign}$${(abs / 1e9).toFixed(2)}B`;
      if (abs >= 1e6) return `${sign}$${(abs / 1e6).toFixed(1)}M`;
      if (abs >= 1e3) return `${sign}$${(abs / 1e3).toFixed(0)}K`;
      return `${sign}$${abs.toFixed(0)}`;
    }

    function median(arr) {
      if (!arr.length) return null;
      const s = [...arr].sort((a, b) => a - b);
      const mid = Math.floor(s.length / 2);
      return s.length % 2 !== 0 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
    }

    function getFilteredMovies() {
      const g = genreSelect.value;
      const dec = decadeSelect.value;
      const mode = attrSelect.value;
      const finOnly = finSelect.value === "valid";
      const minVotes = parseInt(minVotesInput.value || "0", 10) || 0;

      return MOVIES.filter(m => {
        if (g !== "ALL") {
          if (mode === "primary" && m.pg !== g) return false;
          if (mode === "full" && !m.gs.includes(g)) return false;
        }
        if (dec !== "ALL" && m.dec !== dec) return false;
        if (finOnly && m.vf !== 1) return false;
        if (m.vc < minVotes) return false;
        return true;
      });
    }

    function renderKpis(filtered) {
      const revList = filtered.filter(m => m.r !== null).map(m => m.r);
      const finMovies = filtered.filter(m => m.vf === 1);
      const profitList = finMovies.map(m => m.p);
      const roiList = finMovies.map(m => m.roi).filter(v => v !== null);
      const voted = filtered.filter(m => m.zv === 0 && m.va !== null);

      const totalRev = revList.reduce((a, b) => a + b, 0);
      const totalProfit = profitList.reduce((a, b) => a + b, 0);
      const avgRating = voted.length ? voted.reduce((a, m) => a + m.va, 0) / voted.length : null;
      const medRoi = median(roiList);
      const profRate = finMovies.length ? (finMovies.filter(m => m.p > 0).length / finMovies.length) * 100 : 0;

      document.getElementById("kpiMovies").textContent = filtered.length.toLocaleString();
      document.getElementById("kpiMoviesSub").textContent = `${finMovies.length.toLocaleString()} verified financial titles`;
      document.getElementById("kpiRevenue").textContent = fmtUsd(totalRev);
      document.getElementById("kpiRevenueSub").textContent = `${revList.length.toLocaleString()} revenue-reporting films`;
      document.getElementById("kpiProfit").textContent = fmtUsd(totalProfit);
      document.getElementById("kpiProfitSub").textContent = `${profRate.toFixed(1)}% profitable rate`;
      document.getElementById("kpiRating").textContent = avgRating !== null ? `${avgRating.toFixed(2)} / 10` : "—";
      document.getElementById("kpiRatingSub").textContent = `${voted.length.toLocaleString()} voted titles`;
      document.getElementById("kpiRoi").textContent = medRoi !== null ? `${medRoi.toFixed(1)}%` : "—";
      document.getElementById("kpiRoiSub").textContent = `Median ROI across verified titles`;

      document.getElementById("activeScopeBadge").textContent =
        `${filtered.length.toLocaleString()} Movies | Genre: ${genreSelect.value} | Decade: ${decadeSelect.value}`;
    }

    function renderGenreBars(baseNoGenre) {
      const mode = attrSelect.value;
      const map = new Map();

      baseNoGenre.forEach(m => {
        const gList = mode === "primary" ? [m.pg] : m.gs;
        gList.forEach(g => {
          if (!map.has(g)) map.set(g, { genre: g, rev: 0, count: 0, ratingSum: 0, votedCnt: 0 });
          const rec = map.get(g);
          rec.count += 1;
          if (m.r !== null) rec.rev += m.r;
          if (m.zv === 0 && m.va !== null) { rec.ratingSum += m.va; rec.votedCnt += 1; }
        });
      });

      const rows = [...map.values()].sort((a, b) => b.rev - a.rev);
      const maxRev = Math.max(1, ...rows.map(r => r.rev));
      const container = document.getElementById("genreBars");
      container.innerHTML = "";

      rows.forEach(r => {
        const avgR = r.votedCnt ? (r.ratingSum / r.votedCnt).toFixed(2) : "—";
        const row = document.createElement("div");
        row.className = "bar-row" + (genreSelect.value === r.genre ? " active" : "");
        row.title = `Click to filter by ${r.genre} (${r.count} movies)`;
        row.innerHTML = `
          <div class="bar-label">${r.genre} (${r.count})</div>
          <div class="bar-track"><div class="bar-fill" style="width:${(r.rev / maxRev) * 100}%"></div></div>
          <div class="bar-metric">${fmtUsd(r.rev)} | ${avgR}</div>
        `;
        row.addEventListener("click", () => {
          genreSelect.value = (genreSelect.value === r.genre) ? "ALL" : r.genre;
          renderAll();
        });
        container.appendChild(row);
      });
    }

    function renderTop10(filtered) {
      const top10 = filtered
        .filter(m => m.vf === 1 && m.p !== null)
        .sort((a, b) => b.p - a.p)
        .slice(0, 10);
      const maxP = Math.max(1, ...top10.map(m => m.p));
      const container = document.getElementById("top10Bars");
      container.innerHTML = "";
      if (!top10.length) {
        container.innerHTML = `<div style="color:#64748b;font-size:0.85rem;">No verified-financial titles match the active filters.</div>`;
        return;
      }
      top10.forEach((m, idx) => {
        const row = document.createElement("div");
        row.className = "bar-row";
        row.innerHTML = `
          <div class="bar-label" title="${m.t}">${idx + 1}. ${m.t}</div>
          <div class="bar-track"><div class="bar-fill teal" style="width:${Math.max(0, m.p / maxP) * 100}%"></div></div>
          <div class="bar-metric">${fmtUsd(m.p)} | ${m.va ?? "—"}</div>
        `;
        container.appendChild(row);
      });
    }

    function renderYearTrend(filtered) {
      const svg = document.getElementById("yearTrendSvg");
      const byYear = new Map();
      filtered.forEach(m => {
        if (!m.y || m.y < 1980) return;
        if (!byYear.has(m.y)) byYear.set(m.y, { y: m.y, rev: 0, rSum: 0, vCnt: 0 });
        const rec = byYear.get(m.y);
        if (m.r !== null) rec.rev += m.r;
        if (m.zv === 0 && m.va !== null) { rec.rSum += m.va; rec.vCnt += 1; }
      });
      const pts = [...byYear.values()].sort((a, b) => a.y - b.y);
      if (!pts.length) {
        svg.innerHTML = `<text x="320" y="150" text-anchor="middle" fill="#64748b" font-size="13">No data from 1980+ in selection</text>`;
        return;
      }

      const W = 640, H = 300, padL = 52, padR = 44, padT = 22, padB = 38;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const maxRev = Math.max(1, ...pts.map(p => p.rev));
      const barW = Math.max(3, plotW / pts.length - 2);

      let html = `<line x1="${padL}" y1="${padT + plotH}" x2="${W - padR}" y2="${padT + plotH}" stroke="#cbd5e1"/>`;
      // Y-axis grid
      for (let i = 0; i <= 4; i++) {
        const yPos = padT + (plotH * i) / 4;
        const valB = ((maxRev * (4 - i)) / 4 / 1e9).toFixed(1);
        html += `<line x1="${padL}" y1="${yPos}" x2="${W - padR}" y2="${yPos}" stroke="#f1f5f9"/>`;
        html += `<text x="${padL - 6}" y="${yPos + 4}" text-anchor="end" font-size="10" fill="#64748b">$${valB}B</text>`;
      }

      let linePoints = [];
      pts.forEach((p, idx) => {
        const x = padL + (idx + 0.5) * (plotW / pts.length);
        const h = (p.rev / maxRev) * plotH;
        const y = padT + plotH - h;
        html += `<rect x="${x - barW / 2}" y="${y}" width="${barW}" height="${h}" fill="#60a5fa" opacity="0.78"><title>${p.y}: ${fmtUsd(p.rev)}</title></rect>`;
        if (p.vCnt > 0) {
          const avgR = p.rSum / p.vCnt;
          const ry = padT + plotH - ((Math.min(9, Math.max(4, avgR)) - 4) / 5) * plotH;
          linePoints.push(`${x.toFixed(1)},${ry.toFixed(1)}`);
        }
        if (idx === 0 || idx === pts.length - 1 || p.y % 5 === 0) {
          html += `<text x="${x}" y="${H - 14}" text-anchor="middle" font-size="10" fill="#64748b">${p.y}</text>`;
        }
      });

      if (linePoints.length > 1) {
        html += `<polyline fill="none" stroke="#b91c1c" stroke-width="2" points="${linePoints.join(" ")}" />`;
      }
      html += `<text x="${W - padR + 6}" y="${padT + 8}" font-size="10" fill="#b91c1c">9.0 ★</text>`;
      html += `<text x="${W - padR + 6}" y="${padT + plotH}" font-size="10" fill="#b91c1c">4.0 ★</text>`;
      svg.innerHTML = html;
    }

    function renderScatter(filtered) {
      const svg = document.getElementById("scatterSvg");
      const pts = filtered
        .filter(m => m.vf === 1 && m.zv === 0 && m.va !== null && m.r !== null)
        .sort((a, b) => b.vc - a.vc)
        .slice(0, 400);

      if (!pts.length) {
        svg.innerHTML = `<text x="320" y="150" text-anchor="middle" fill="#64748b" font-size="13">No verified-financial titles in selection</text>`;
        return;
      }

      const W = 640, H = 300, padL = 56, padR = 20, padT = 20, padB = 38;
      const plotW = W - padL - padR, plotH = H - padT - padB;
      const maxRev = Math.max(1e8, ...pts.map(p => p.r));

      let html = `<line x1="${padL}" y1="${padT + plotH}" x2="${W - padR}" y2="${padT + plotH}" stroke="#cbd5e1"/>`;
      html += `<line x1="${padL}" y1="${padT}" x2="${padL}" y2="${padT + plotH}" stroke="#cbd5e1"/>`;

      for (let r = 2; r <= 9; r += 1) {
        const x = padL + ((r - 2) / 7) * plotW;
        html += `<text x="${x}" y="${H - 14}" text-anchor="middle" font-size="10" fill="#64748b">${r}.0</text>`;
      }
      for (let i = 0; i <= 4; i++) {
        const yPos = padT + (plotH * i) / 4;
        const valB = ((maxRev * (4 - i)) / 4 / 1e9).toFixed(1);
        html += `<line x1="${padL}" y1="${yPos}" x2="${W - padR}" y2="${yPos}" stroke="#f1f5f9"/>`;
        html += `<text x="${padL - 6}" y="${yPos + 4}" text-anchor="end" font-size="10" fill="#64748b">$${valB}B</text>`;
      }

      pts.forEach(m => {
        const clampedVa = Math.min(9, Math.max(2, m.va));
        const x = padL + ((clampedVa - 2) / 7) * plotW;
        const y = padT + plotH - (m.r / maxRev) * plotH;
        const color = m.p > 0 ? "#0f766e" : "#dc2626";
        html += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4" fill="${color}" opacity="0.55"><title>${m.t} (${m.y ?? "?"}) | Rating: ${m.va} | Revenue: ${fmtUsd(m.r)} | Profit: ${fmtUsd(m.p)}</title></circle>`;
      });

      svg.innerHTML = html;
    }

    function renderTable(filtered) {
      const q = searchBox.value.trim().toLowerCase();
      let rows = filtered;
      if (q) {
        rows = rows.filter(m =>
          m.t.toLowerCase().includes(q) ||
          (m.dir && m.dir.toLowerCase().includes(q)) ||
          m.gs.some(g => g.toLowerCase().includes(q))
        );
      }

      rows = [...rows].sort((a, b) => {
        const va = a[sortCol], vb = b[sortCol];
        if (va === null && vb === null) return 0;
        if (va === null) return 1;
        if (vb === null) return -1;
        if (typeof va === "string") return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
        return sortAsc ? va - vb : vb - va;
      });

      const shown = rows.slice(0, 100);
      document.getElementById("tableCountLabel").textContent =
        `Showing ${shown.length} of ${rows.length.toLocaleString()} matching movies`;

      const tbody = document.getElementById("movieTableBody");
      tbody.innerHTML = shown.map(m => {
        let flags = "";
        if (m.vf === 1) flags += `<span class="dq-tag dq-ok">Verified</span>`;
        if (m.mb === 1) flags += `<span class="dq-tag dq-warn">No Budget</span>`;
        if (m.zr === 1) flags += `<span class="dq-tag dq-warn">Zero Rev</span>`;
        if (m.ua === 1) flags += `<span class="dq-tag dq-bad">Unit Anomaly</span>`;
        if (m.zv === 1) flags += `<span class="dq-tag dq-bad">0 Votes</span>`;

        return `
          <tr>
            <td><strong>${m.t}</strong></td>
            <td class="num">${m.y ?? "—"}</td>
            <td>${m.pg}</td>
            <td>${m.dir ?? "Unknown"}</td>
            <td class="num">${fmtUsd(m.b)}</td>
            <td class="num">${fmtUsd(m.r)}</td>
            <td class="num">${fmtUsd(m.p)}</td>
            <td class="num">${m.roi !== null ? m.roi.toFixed(1) + "%" : "—"}</td>
            <td class="num">${m.va !== null ? m.va.toFixed(1) : "—"}</td>
            <td>${flags}</td>
          </tr>
        `;
      }).join("");
    }

    function renderAll() {
      const dec = decadeSelect.value;
      const finOnly = finSelect.value === "valid";
      const minVotes = parseInt(minVotesInput.value || "0", 10) || 0;
      const baseNoGenre = MOVIES.filter(m =>
        (dec === "ALL" || m.dec === dec) &&
        (!finOnly || m.vf === 1) &&
        m.vc >= minVotes
      );

      const filtered = getFilteredMovies();
      renderKpis(filtered);
      renderGenreBars(baseNoGenre);
      renderTop10(filtered);
      renderYearTrend(filtered);
      renderScatter(filtered);
      renderTable(filtered);
    }

    [genreSelect, decadeSelect, attrSelect, finSelect, minVotesInput, searchBox].forEach(el => {
      el.addEventListener("input", renderAll);
      el.addEventListener("change", renderAll);
    });

    document.querySelectorAll("th[data-sort]").forEach(th => {
      th.addEventListener("click", () => {
        const col = th.getAttribute("data-sort");
        if (sortCol === col) sortAsc = !sortAsc;
        else { sortCol = col; sortAsc = (col === "t" || col === "pg" || col === "dir"); }
        renderAll();
      });
    });

    document.getElementById("resetBtn").addEventListener("click", () => {
      genreSelect.value = "ALL";
      decadeSelect.value = "ALL";
      attrSelect.value = "full";
      finSelect.value = "all";
      minVotesInput.value = "0";
      searchBox.value = "";
      renderAll();
    });

    renderAll();
  </script>
</body>
</html>
"""


def main() -> None:
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    payload = build_payload()
    payload_json = json.dumps(payload, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__PAYLOAD_JSON__", payload_json)
    out_path = DASHBOARD_DIR / "index.html"
    out_path.write_text(html, encoding="utf-8")
    print(f"Generated interactive dashboard: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
