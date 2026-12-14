# Executive Insights Summary — Movie Ratings and Box-Office Analysis

## 1. Headline Findings (TMDB 5000 Catalog)
- **Catalog Scale & Profitability:** Across **4,803** titles, **3,211** films have verified production budgets and box-office revenues ($\ge \$1,000$). Within this verified cohort, total gross revenue reaches **\$395.10B** (across all revenue-reporting films) with **\$260.26B** in net profit, a **75.76% profitable release rate**, and a **median ROI of 130.45%**.
- **Budget & Audience Volume Drive Box Office Far More Than Rating Score:**
  - Budget vs. Revenue correlation: **`r = 0.7045`** (strong positive)
  - Vote Count (audience reach) vs. Revenue correlation: **`r = 0.7557`** (strongest signal)
  - Rating (`vote_average`) vs. Revenue correlation: **`r = 0.1891`** (weak positive — high ratings help longevity and franchise trust, but big budgets and marketing scale dominate raw gross).

---

## 2. Genre Performance: Blockbuster Gross vs. Critical Acclaim
Using **Full-Credit Attribution** (each film credited to every genre tag it carries):
- **Top Grossing Genres:**
  1. **Adventure** — **\$164.84B** total revenue across 790 titles (avg **\$244.21M** per reporting film; avg rating **6.16**; **\$112.84B** net profit)
  2. **Action** — **\$162.96B** total revenue across 1,154 titles (avg **\$173.36M**; avg rating **6.02**; **\$105.04B** net profit)
  3. **Comedy** — **\$122.76B** total revenue across 1,722 titles (avg **\$104.57M**; avg rating **5.99**; **\$80.32B** net profit)
  4. **Drama** — **\$119.71B** total revenue across 2,297 titles (avg **\$78.40M**; avg rating **6.45**; **\$74.87B** net profit)
  5. **Thriller** — **\$103.25B** total revenue across 1,274 titles (avg **\$107.66M**; avg rating **6.05**; **\$64.74B** net profit)
- **Highest Average Revenue per Film:** **Animation** leads all genres in average revenue per reporting film (**\$276.50M**, avg rating **6.34**, median ROI **178.73%**), followed by **Adventure** (**\$244.21M**) and **Fantasy** (**\$233.57M**).
- **Highest Rated Genres (`vote_count > 0`):** **History** (**6.72**), **War** (**6.71**), and **Documentary** (**6.66**) earn the strongest audience ratings despite smaller box-office footprints, whereas **Horror** has the lowest average rating (**5.69**) yet boasts the **2nd-highest median ROI (189.73%)** due to disciplined production budgets (behind **Music** at **212.30%** median ROI).

![Genre Revenue and Rating](charts/genre_revenue_and_rating.png)

---

## 3. Top 10 Most Profitable Movies (Verified Financials)
| Rank | Title | Year | Primary Genre | Director | Budget | Revenue | Net Profit | ROI % | Rating |
|---:|---|---:|---|---|---:|---:|---:|---:|---:|
| 1 | *Avatar* | 2009 | Action | James Cameron | \$237.0M | \$2,788.0M | **\$2,551.0M** | 1,076.4% | 7.2 |
| 2 | *Titanic* | 1997 | Drama | James Cameron | \$200.0M | \$1,845.0M | **\$1,645.0M** | 822.5% | 7.5 |
| 3 | *Jurassic World* | 2015 | Action | Colin Trevorrow | \$150.0M | \$1,513.5M | **\$1,363.5M** | 909.0% | 6.5 |
| 4 | *Furious 7* | 2015 | Action | James Wan | \$190.0M | \$1,506.2M | **\$1,316.2M** | 692.8% | 7.3 |
| 5 | *The Avengers* | 2012 | Science Fiction | Joss Whedon | \$220.0M | \$1,519.6M | **\$1,299.6M** | 590.7% | 7.4 |
| 6 | *Avengers: Age of Ultron* | 2015 | Action | Joss Whedon | \$280.0M | \$1,405.4M | **\$1,125.4M** | 401.9% | 7.3 |
| 7 | *Frozen* | 2013 | Animation | Chris Buck | \$150.0M | \$1,274.2M | **\$1,124.2M** | 749.5% | 7.3 |
| 8 | *Minions* | 2015 | Family | Kyle Balda | \$74.0M | \$1,156.7M | **\$1,082.7M** | 1,463.2% | 6.4 |
| 9 | *The Lord of the Rings: The Return of the King* | 2003 | Adventure | Peter Jackson | \$94.0M | \$1,118.9M | **\$1,024.9M** | 1,090.3% | 8.1 |
| 10 | *Iron Man 3* | 2013 | Action | Shane Black | \$200.0M | \$1,215.4M | **\$1,015.4M** | 507.7% | 6.8 |

- **Franchise & Tentpole Concentration:** 9 of the Top 10 profit leaders are tentpole Action, Adventure, Sci-Fi, or Family/Animation franchises released between 2003 and 2015; **James Cameron** directs both #1 (*Avatar*) and #2 (*Titanic*).

![Top 10 Movies by Net Profit](charts/top10_movies_by_profit.png)

---

## 4. Yearly Box-Office & Correlation Visuals
- Annual box-office volume expanded dramatically from the 1990s through 2015 while average ratings trended slightly lower as release volume broadened across mid-budget and commercial releases.

![Yearly Revenue and Rating Trend](charts/yearly_revenue_and_rating_trend.png)
![Budget, Rating, and Revenue Correlations](charts/correlations_budget_rating_revenue.png)

---

## 5. Recommendations for Studio Portfolio Strategy
1. **Balance High-Gross Tentpoles with High-ROI Genres:** Pair high-budget **Adventure/Action/Animation** tentpoles (which capture top absolute profit) with disciplined-budget **Horror** (189.7% median ROI) and **Music** (212.3% median ROI) slates to stabilize portfolio returns.
2. **Always Enforce Financial Quality Gates in Analytics:** Excluding the 1,037 missing-budget, 1,427 zero-revenue, and 44 unit-scale anomaly rows prevents severe distortion in ROI and break-even dashboards.
3. **Report Multi-Genre Metrics Transparently:** Present Full-Credit genre performance alongside Primary-Genre / Split-Weighted rollups so executive teams never double-count total studio revenue.
