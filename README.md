# 🎵 Atlantic Spain Analytics — Content Maturity, Release Lifecycle & Playlist Rotation Analysis

Song-level lifecycle intelligence for Atlantic Recording Corporation's Spain Top 50 chart — built from 555 daily snapshots (27,800 rows, 18 May 2024 – 27 November 2025) to answer how long songs survive on the chart, whether the market favors fresh releases or catalog tracks, and how content attributes shape entry speed and exit rate.

**Headline finding:** Spain's Top 50 is a fast-rotating, low-durability market — the median song survives just **13 days**, and singles outlast album tracks by **more than 3x** (27 vs. 8 median days) despite reaching the same peak position. See [Key Findings](#-key-findings).

---

## 📌 Project Overview

Built for Atlantic Recording Corporation to close a specific intelligence gap: daily Top 50 data existed, but no one had turned it into *lifecycle* intelligence — how songs actually behave over time on the chart, not just where they rank on a given day. Release and marketing strategy in Spain risked being copied from the US/UK markets, which behave structurally differently.

This project delivers the full brief: song-level lifecycle construction, a 5-stage lifecycle classification, playlist churn/rotation analysis, content-attribute comparisons (explicit vs. clean, single vs. album), a popularity-vs-chart-position lag analysis, a research paper, and a live interactive Streamlit dashboard.

---

## 🛠 Tools & Libraries
- Python (Pandas, NumPy)
- Matplotlib / Seaborn
- Streamlit (interactive dashboard)
- Jupyter Notebook

---

## 🔄 Project Workflow

### 1️⃣ Data Cleaning & Validation
- Parsed dates (source format DD-MM-YYYY), standardized song/artist text fields
- Confirmed exactly 50 rows/day was the expectation, then **found and fixed a real anomaly**: 2025-03-01 contained 100 rows (two overlapping scrapes). The first block was retained, restoring 50 rows/day across all 555 days (27,800 → 27,750 cleaned rows).
- **Solved a genuine song-identity problem**: 30 songs had their credited-artist string change mid-run (e.g., a remix credit added later). Grouping by raw song+artist string would have split these songs' lifecycles in two. Built a canonical `song_id` from normalized title + primary artist instead, and validated it against all 37 cases where two different songs shared an identical title — it correctly separated genuine duplicates from credit-variant same-song entries in every case.
- No missing values across any of the 10 source fields.

### 2️⃣ Song Lifecycle Construction
For each of the 545 unique songs:
- Entry Date, Exit Date, Total Days on Playlist (distinct charted days, not calendar span — correctly handles re-entries)
- Peak Position, Peak Date, Time to Peak
- Number of Runs (2-day gap tolerance to distinguish real re-entries from 4 known missing-snapshot dates in the raw feed)

### 3️⃣ Lifecycle Stage Classification
Five stages (New Entry, Growth, Peak, Mature, Decline) classified using **5-day rolling average position** rather than single-day snapshots, to avoid noise from daily rank fluctuation. Thresholds (7-day New Entry cutoff, 2-rank Growth trigger, 10-rank Decline trigger) are disclosed as methodology judgment calls, tuned by inspecting the resulting stage distribution — not pulled from an external industry standard.

### 4️⃣ Rotation & Content Attribute Analysis
- Daily entry/exit churn, normalized to chart size, rolled up monthly
- Explicit vs. clean, single vs. album, duration, and album-size comparisons against lifecycle outcomes

### 5️⃣ Popularity vs. Lifecycle Maturity
Compared each song's popularity-peak date against its chart-position-peak date to test whether popularity score leads or lags actual chart performance.

### 6️⃣ Right-Censoring Handling
50 songs were still charting as of the last date in the dataset — their true lifespan isn't known yet. These are **excluded from average/median duration statistics** to avoid understating typical lifespan, and flagged wherever they could affect interpretation.

---

## 📈 Key Findings

### 1. Durable chart presence is uncommon — most songs are entering or declining, not stable
88% of the 545 songs fall into New Entry or Decline stages; only 12% are in Mature, Peak, or Growth at any given time. Median chart tenure (finished runs only) is **13 days**; the mean is far higher (51.3 days) because a small number of long-running catalog tracks skew it — the longest-running song spent **538 days** on the chart. The median is the representative figure for *typical* song behavior.

### 2. Singles outlast albums by more than 3x — at the same peak position
| Metric | Single | Album |
|---|---|---|
| Median days on chart | **27** | **8** |
| Mean peak position | ~22 | ~24 |

Album tracks aren't weaker performers — they reach essentially the same peak position as singles — they simply **exit far faster once charted**. This is the strongest content-attribute effect in the entire analysis, and directly actionable: release strategy, not song quality, explains the gap.

### 3. Explicit content is not a meaningful differentiator
Peak position and time-to-peak were similar between explicit and clean tracks — a genuine null result, worth reporting precisely because it rules out a commonly assumed effect rather than confirming one.

### 4. Duration and album size don't predict longevity
Song duration (r = 0.023) and album track count (r = −0.068) both show effectively zero correlation with days on chart — neither should be used as a pitching or curation criterion in this market.

### 5. Popularity score is a lagging indicator, not a leading one
Popularity typically peaks **4 days after** chart position peaks (median lag), meaning by the time a song's popularity score is highest, it has usually already peaked on the chart and started declining. Chart position — not the popularity score — is the correct early-warning signal.

### 6. Rotation intensity is drifting upward, not stable
Monthly churn rose from roughly 4–6% (mid-2024) to 6–10% (mid-to-late 2025), excluding the truncated final month. The market is rotating faster over time, not holding a constant baseline — release strategy assumptions should be revisited periodically rather than set once.

### 7. Re-entries are common enough to plan around
149 songs (27%) re-entered the chart after an initial exit — a chart exit shouldn't be treated as final for promotion planning purposes.

---

## 💡 Recommendations
- **Front-load release marketing** into the first 1–2 weeks post-release, given the 13-day median lifespan
- **Favor single releases** where longevity matters — same peak position, 3x+ longer chart life than album tracks
- **Don't use duration or album size as pitching criteria** — both are statistical null results here
- **Use chart position, not popularity score, as the early-warning signal** — popularity lags by ~4 days
- **Plan re-promotion around likely re-entry windows** rather than treating an exit as final — 27% of songs come back
- **Revisit rotation assumptions quarterly** — churn intensity is trending up, not flat

---

## ⚠️ Methodology Caveats
- Lifecycle-stage thresholds (7-day, 2-rank, 10-rank cutoffs) are disclosed judgment calls, tuned for a reasonable stage-distribution split — not derived from an external industry standard.
- 50 currently-active songs are right-censored and excluded from duration statistics for that reason; their eventual full lifespan is unknown.
- The final month of data (November 2025) is truncated and its churn reading is provisional.

---

## 📂 Repository Structure
- `Data/` → raw and cleaned snapshot data
- `Processed_Data/` → song lifecycle tables, daily/monthly churn, static attributes
- `Notebook/` → full analysis notebook
- `App/Dashboard.py` → Streamlit dashboard (lifecycle timelines, churn analytics, content comparisons, song drill-down)
- `Research_Paper/` → full research paper (EDA, methodology, findings, recommendations)
- `Project_Requirement_Document/` → original brief
- `Screenshot/` → dashboard preview

---

## 📷 Dashboard Preview
![Dashboard Overview](Screenshot/streamlit_overview.png)

---

## 🎯 Skills Demonstrated
- Resolving a genuine entity-resolution problem (credited-artist drift) with a validated canonical-ID scheme, not just deduplication
- Correct handling of right-censored data — excluding still-active observations from duration statistics rather than treating them as complete
- Disclosing classification thresholds as judgment calls rather than presenting them as fixed standards
- Correlation and lag analysis to test (and correctly reject) commonly assumed relationships (duration/size vs. retention)
- Every quantitative claim in this README was independently re-derived from the raw dataset before being written
