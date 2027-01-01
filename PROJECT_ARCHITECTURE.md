# Project Architecture

This document explains how the **IPO GMP Reality Checker** is structured, how data flows from CSV storage through validation and KPI analytics into the CLI and Streamlit dashboard, and why key design choices were made.

---

## 1. Repository Structure

```text
ipo_gmp_checker_stage1/
├── .streamlit/
│   └── config.toml                    # Dark navy-blue Streamlit theme & server settings
├── data/
│   ├── ipo_data.csv                   # Active dataset: 46 REAL + 1 SYNTHETIC (23 cols)
│   ├── ipo_unavailable_gmp_audit.csv  # Excluded IPOs lacking verified GMP (1 row, 17 cols)
│   ├── ipo_data_backup_20270101.csv   # Immutable backup of original 4-row Stage 1 CSV
│   ├── ipo_data_pre_audit_47rows.csv  # Pre-audit snapshot before URL/price corrections
│   └── DATA_QUALITY_REPORT.md         # Record-level audit report & manual checks
├── src/
│   ├── __init__.py                    # Package marker
│   ├── calculations.py                # Single source of truth: validate, compute, load
│   └── dashboard_utils.py             # KPI aggregation, table builder, Plotly chart factories
├── main.py                            # Standalone CLI summary & data validation runner
├── app.py                             # Interactive Streamlit FinTech web dashboard
├── requirements.txt                   # pandas>=2.2, streamlit>=1.40, plotly>=5.22
├── README.md                          # Portfolio overview & quick-start guide
├── DATA_DICTIONARY.md                 # Column-by-column schema specification
├── DATA_LIMITATIONS.md                # GMP caveats, conflicts, and verification tiers
├── PROJECT_ARCHITECTURE.md            # This architecture document
└── INTERVIEW_GUIDE.md                 # 15 MBA FinTech interview Q&As
```

*(Local runtime folders `.venv/` and `__pycache__/` are created by Python and excluded from documentation diagrams.)*

---

## 2. End-to-End Data Flow

```mermaid
flowchart LR
    CSV["data/ipo_data.csv (47 rows)"] --> LOAD["src/calculations.py :: load_data()"]
    LOAD --> VAL["validate(df)"]
    VAL --> CALC["add_calculations(df)"]
    CALC --> CLI["main.py (CLI Table)"]
    CALC --> CACHE["app.py :: get_ipo_dataset() (mtime cache)"]
    CACHE --> FILT["Sidebar Filters (Scope + IPOs)"]
    FILT --> KPI["src/dashboard_utils.py :: compute_kpis()"]
    FILT --> CHARTS["Plotly Charts (4 interactive views)"]
    FILT --> TABLE["Styled Comparison Table + CSV Export"]
    FILT --> AUDIT["Expandable Source Audit Trail"]
    UNAVAIL["data/ipo_unavailable_gmp_audit.csv"] -. "Excluded from numeric stats" .-> REPORT["data/DATA_QUALITY_REPORT.md"]
```

---

## 3. Layer-by-Layer Responsibilities

### Layer 1: Data & Audit Storage (`data/`)
- **`data/ipo_data.csv`**: Contains the 10 core required columns plus 13 audit/snapshot columns. Extra columns are preserved seamlessly by `src/calculations.py`.
- **`data/ipo_unavailable_gmp_audit.csv`**: Quarantine table for real IPOs whose final pre-listing GMP cannot be verified as a numeric quote (currently `Capital Small Finance Bank IPO`). Keeping it separate prevents `NaN` pollution or guessed values in KPIs.
- **Immutable Backups**: `ipo_data_backup_20270101.csv` (original Stage 1 file) and `ipo_data_pre_audit_47rows.csv` (pre-audit state) enable full before/after reproducibility.

### Layer 2: Core Validation & Calculation Engine (`src/calculations.py`)
Designed as the **single source of truth** shared by both the CLI and web app so formulas can never drift:
- `REQUIRED`: Enforces presence of 10 core schema columns.
- `validate(df)`:
  - Checks non-empty `ipo_name` and `company_name`.
  - Coerces `issue_price`, `gmp`, `actual_listing_price`, and `subscription_times` to numeric, flagging non-numeric text with CSV-aligned row numbers (`index + 2`).
  - Enforces business invariants: `issue_price > 0`, `gmp` required (`0`/negative allowed), `issue_price + gmp > 0`, `actual_listing_price > 0`, `subscription_times >= 0`.
  - Parses `listing_date` strictly with `format="%Y-%m-%d"`.
  - Enforces `data_status in {"REAL", "SYNTHETIC"}` and case-insensitive uniqueness on `ipo_name`.
- `add_calculations(df)`:
  - `estimated_listing_price = issue_price + gmp`
  - `estimated_gain_pct = gmp / issue_price * 100`
  - `actual_gain_pct = (actual_listing_price - issue_price) / issue_price * 100`
  - `error_pct_points = actual_gain_pct - estimated_gain_pct`
- `load_data(path)`: Wraps `pd.read_csv()` with friendly `FileNotFoundError` / `EmptyDataError` messages, then chains `add_calculations(validate(raw))`.

### Layer 3: Presentation Helpers & Visualization (`src/dashboard_utils.py`)
Keeps `app.py` readable and independently testable without duplicating core pricing math:
- `enrich_for_display(df)`: Adds non-destructive display fields (`short_name`, `chart_label` appending `[DEMO]` for `SYNTHETIC` rows, `direction_hit`, `direction_status`, `abs_error_pp`).
- `compute_kpis(df)`: Returns safe dictionary of portfolio-level metrics (`total_ipos`, `real_count`, `synthetic_count`, `avg_gmp`, `avg_est_gain_pct`, `avg_actual_gain_pct`, `mae_pp`, `rmse_pp`, `bias_pp`, `directional_hits`, `directional_accuracy_pct`), gracefully handling empty selections.
- Plotly Chart Factories (all styled with institutional navy palette `#0B1220` / `#111D33` / `#38BDF8` / `#10B981` / `#F43F5E` / `#F59E0B`):
  - `build_gain_comparison_chart(df)` — Grouped bar chart (`Estimated Gain %` vs. `Actual Gain %`; amber hatched bars for `SYNTHETIC`).
  - `build_error_chart(df)` — Horizontal diverging bar chart (`Prediction Error` in pp).
  - `build_price_comparison_chart(df, log_scale)` — Dumbbell chart (`Issue → Estimated → Actual ₹`) with linear/log toggle so ₹30 issues (*Sagility*) and ₹1,960 issues (*Hyundai*) stay readable together.
  - `build_subscription_scatter(df)` — Scatter plot (`Subscription Multiple ×` vs. `Actual Gain %`), segmented by `REAL` vs. `SYNTHETIC`.
- `build_comparison_table(df)`: Formats the 10-column comparison DataFrame ready for `st.dataframe()` and CSV download.

### Layer 4: Interfaces (`main.py` & `app.py`)
- **`main.py`**: Minimal CLI script for fast terminal validation and smoke testing. Prints 6 key columns rounded to 2 decimal places; exits with code `1` on validation errors.
- **`app.py`**:
  - Uses `@st.cache_data` keyed on `(path_str, file_mtime)` so editing `data/ipo_data.csv` automatically invalidates cache on refresh.
  - Injects custom CSS (responsive 4→2→1 KPI grid, tabular numerals, hover elevation, amber `SYNTHETIC` alert banner) complementing `.streamlit/config.toml`.
  - Dynamically renders audit columns (`GMP Obs. Date`, `Date Precision`, `Verification`, `Source Domain(s)`) inside the Audit Trail expander whenever present, preserving backward compatibility with the Stage 1 10-column backup CSV.

---

## 4. Key Architectural Decisions

| Decision | Rationale |
| --- | --- |
| **Single calculation module (`src/calculations.py`)** | Prevents divergence between CLI outputs and dashboard metrics. |
| **Separate `ipo_unavailable_gmp_audit.csv`** | Upholds data integrity (no guessed GMPs) while keeping existing numeric validation unbroken. |
| **`mtime`-keyed `@st.cache_data`** | Fast reruns on filter changes while automatically reflecting CSV edits without restarting Streamlit. |
| **Explicit `REAL` / `SYNTHETIC` separation** | Lets portfolio reviewers test demo-data handling safely while isolating real-market conclusions with one click. |
| **Pure Plotly figure factories in `dashboard_utils.py`** | Enables automated unit/smoke testing of KPIs and charts without launching a browser. |
| **Isolated `.venv` + direct executable launch** | Avoids global Python conflicts and PowerShell script-execution policy errors on Windows. |

---

## 5. Verification & Testing Strategy

All layers are validated without external test frameworks:
1. **Syntax verification:** `python -m py_compile` across `main.py`, `src/calculations.py`, `src/dashboard_utils.py`, and `app.py`.
2. **Schema & formula reconciliation:** Compare CSV snapshot columns against live `src/calculations.load_data()` outputs (max rounding diff `0.005`).
3. **Helper smoke tests:** Exercise `compute_kpis()` and all 4 chart factories on `ALL`, `REAL`, `SYNTHETIC`, and empty DataFrames.
4. **Automated UI tests (`streamlit.testing.v1.AppTest`):** Run `app.py` across default, `REAL IPOs Only`, `SYNTHETIC Demo Only`, empty selection, and linear/log chart toggle—asserting `0` exceptions and `0` errors.
5. **Live HTTP probe:** Start Uvicorn/Streamlit on `127.0.0.1:8501` and confirm `200 ok` on `/_stcore/health` and `200` on `/`.
6. **Backup integrity:** SHA-256 hash verification confirming `ipo_data_backup_20270101.csv` (`a500f23f2392febd4...`) remains untouched.

---

## 6. Future Enhancement Roadmap

- **Official NSE historical API/circular ingestion** to promote records from `PARTIALLY_VERIFIED` to `VERIFIED`.
- **Standardized T-1 GMP time-series table** (multiple daily snapshots per IPO) to analyze GMP drift over time.
- **Automated `pytest` suite** covering the validation edge cases noted in `DATA_LIMITATIONS.md`.
- **Macro control variables** (e.g., Nifty 50 return between issue close and listing day) to separate market beta from GMP error.
