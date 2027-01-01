# IPO GMP Reality Checker

An end-to-end Python and Streamlit FinTech analytics project that empirically evaluates whether **unofficial Grey Market Premium (GMP)** quotes accurately predict **actual NSE opening listing prices and gains** for Indian mainboard IPOs.

> **Disclaimer:** This project is built strictly for educational and MBA FinTech portfolio purposes. It is **not** investment advice.

---

## 1. Business Problem & Objective

Retail investors in India frequently rely on **Grey Market Premium (GMP)**—an unregulated, over-the-counter quote shared on financial websites—to decide whether to apply for an IPO for listing gains. However:
- GMP quotes are **unofficial, opaque, and inconsistent** across websites.
- Media headlines often cherry-pick blockbuster debuts, hiding discount listings and stale quotes.
- Mixing unverified or demo data with real market records distorts decision-making.

**Objective:** Build a reproducible, auditable analytics pipeline and interactive FinTech dashboard that:
1. Validates IPO input records rigorously before running calculations.
2. Quantifies **estimation error**, **directional hit rate**, **MAE**, **RMSE**, and **bias** between GMP-implied and actual NSE opening gains.
3. Separates **`REAL`** historical IPO records from **`SYNTHETIC`** demo data and excludes **`UNAVAILABLE`** GMP quotes rather than guessing.
4. Maintains a transparent source audit trail with direct publisher URLs, observation-date precision, and cross-source conflict flags.

---

## 2. Key Features

- **Shared Validation & Calculation Engine (`src/calculations.py`):** Single source of truth for schema checks, numeric/date parsing, duplicate detection, and return/error formulas used by both the CLI and web dashboard.
- **CLI Runner (`main.py`):** Fast command-line sanity checker that validates `data/ipo_data.csv` and prints a summary table (or row-level error messages).
- **Interactive Streamlit FinTech Dashboard (`app.py` + `src/dashboard_utils.py`):**
  - Institutional **navy-blue theme** (`.streamlit/config.toml` + custom CSS with tabular numerals).
  - **Dynamic KPI cards:** Total IPOs analysed, Average GMP (₹ & %), Average Actual Listing Gain (% & bias), and GMP Prediction Accuracy (Directional Hit Rate % + MAE).
  - **Executive Insight Strip:** Largest positive surprise, largest downside deviation, and error dispersion (MAE & RMSE).
  - **Interactive Plotly Charts:**
    - Grouped bar chart: Estimated vs. Actual Listing Gain (%)
    - Horizontal diverging bar chart: Prediction Error (pp)
    - Dumbbell chart: Issue → Estimated → Actual Price (₹) with Log Scale toggle
    - Scatter plot: Subscription Multiple (×) vs. Actual Listing Gain (%)
  - **Data Integrity Controls:** Radio filter for `All (REAL + SYNTHETIC)`, `REAL IPOs Only`, or `SYNTHETIC Demo Only`, plus individual IPO multi-select and a live warning banner whenever synthetic rows enter KPIs.
  - **Styled Comparison Table & CSV Export:** Color-coded status/error/direction formatting with one-click CSV download.
  - **Expandable Audit Trail:** Listing dates, subscription multiples, GMP observation dates, date precision, verification status, source domains, clickable source URLs, and audit notes.
- **Data Quality & Audit Trail:** Two preserved backups (`ipo_data_backup_20270101.csv`, `ipo_data_pre_audit_47rows.csv`), a dedicated `ipo_unavailable_gmp_audit.csv` log for excluded records, and `data/DATA_QUALITY_REPORT.md`.

---

## 3. Empirical Results (`REAL IPOs Only`, n = 46)

Sample window: **29 November 2023 – 30 December 2024** (46 Indian mainboard IPOs; 1 `SYNTHETIC` Demo IPO excluded from headline metrics; 1 `UNAVAILABLE` GMP record logged separately).

| Metric | `REAL` Only (n = 46) | `EXACT_DATE` Subset (n = 13) | `PRE_LISTING_WINDOW` (n = 33) | All Records incl. Demo (n = 47) |
| --- | ---: | ---: | ---: | ---: |
| **Average GMP (₹)** | ₹131.59 | ₹195.31 | ₹106.49 | ₹129.22 |
| **Avg Estimated Gain (%)** | +29.75% | +35.77% | +27.38% | +29.54% |
| **Avg Actual Listing Gain (%)** | +30.37% | +46.27% | +24.10% | +29.93% |
| **Average Error Bias (Actual − Est)** | +0.62 pp | +10.51 pp | −3.28 pp | +0.39 pp |
| **Directional Hit Rate** | **76.1%** (35/46) | **76.9%** (10/13) | **75.8%** (25/33) | **76.6%** (36/47) |
| **Mean Absolute Error (MAE)** | **12.80 pp** | 19.89 pp | 10.01 pp | 12.74 pp |
| **Root Mean Squared Error (RMSE)** | **18.54 pp** | 28.33 pp | 12.77 pp | 18.40 pp |

### Additional Verified Highlights (`REAL`, n = 46)
- **Outcome mix:** **35** positive listings (`> 0%`), **2** flat (`0%`), **9** discount listings (`< 0%`).
- **Median Absolute Error:** **11.57 pp**.
- **Linear correlation (`r`):** Estimated vs. Actual Gain = **0.876** | Subscription Multiple vs. Actual Gain = **0.568**.
- **Largest Positive Surprises (beat GMP estimate):**
  1. Unicommerce eSolutions IPO — Est. +50.93% vs. Actual +117.59% (**+66.67 pp**)
  2. Tata Technologies IPO — Est. +80.40% vs. Actual +140.00% (**+59.60 pp**)
  3. Brainbees Solutions (FirstCry) IPO — Est. +11.83% vs. Actual +40.00% (**+28.17 pp**)
- **Largest Downside Deviations (below GMP estimate):**
  1. Arkade Developers IPO — Est. +66.41% vs. Actual +36.72% (**−29.69 pp**)
  2. Northern Arc Capital IPO — Est. +60.84% vs. Actual +33.08% (**−27.76 pp**)
  3. Indegene IPO — Est. +64.16% vs. Actual +44.91% (**−19.25 pp**)
- **Takeaway:** While aggregate bias across the 46 `REAL` IPOs is small (**+0.62 pp**) and ranking correlation is strong (**r = 0.876**), individual listing-day misses average **12.80 pp** (MAE) and nearly **1 in 4** calls miss the direction—making GMP a noisy sentiment indicator rather than a reliable price forecast.

> **Verification Status:** All 46 `REAL` rows currently hold `PARTIALLY_VERIFIED` status (direct publisher URLs resolved and NSE opening prices cross-checked against financial press; **0 rows** are claimed `VERIFIED` pending direct official NSE/BSE circular confirmation). See `DATA_LIMITATIONS.md` and `data/DATA_QUALITY_REPORT.md` for full details.

---

## 4. Technologies Used

| Layer | Technology | Installed Version |
| --- | --- | --- |
| Language & Environment | Python (isolated `.venv`) | `3.15.3` |
| Data Validation & Analysis | `pandas` (`>=2.2`), `numpy` | `pandas 3.1.2`, `numpy 2.6.0` |
| Web Dashboard Framework | `streamlit` (`>=1.40`) | `1.69.0` |
| Interactive Visualization | `plotly` (`>=5.22`) | `7.3.0` |
| Storage & Documentation | Flat CSV datasets, TOML theme, Markdown | — |

---

## 5. How to Run Locally (Windows PowerShell)

```powershell
# 1. Navigate to the project folder
cd C:\Users\asus\.gemini\antigravity\scratch\ipo_gmp_checker_stage1

# 2. Run the CLI validator / table summary
.\.venv\Scripts\python.exe main.py

# 3. Launch the interactive Streamlit dashboard
.\.venv\Scripts\streamlit.exe run app.py
```

The dashboard opens in your browser at `http://localhost:8501`. Press `Ctrl + C` in PowerShell to stop the server.

---

## 6. Documentation Map

- `README.md` — Project overview, metrics, stack, and quick-start guide (this file)
- `DATA_DICTIONARY.md` — Schema definition for every column in both CSV datasets
- `DATA_LIMITATIONS.md` — GMP flaws, source conflicts, audit tiers, and validation caveats
- `PROJECT_ARCHITECTURE.md` — Module flow, design decisions, and file structure
- `INTERVIEW_GUIDE.md` — 15 MBA FinTech & analytics interview questions with data-backed answers
- `data/DATA_QUALITY_REPORT.md` — Record-level audit report, 3 documented NSE price fixes, and manual verification checklist
