# Data Dictionary

Complete column-level specification for all active datasets inside `data/`.

- **Primary dataset:** `data/ipo_data.csv` — **47 rows** (`46 REAL` historical Indian mainboard IPOs + `1 SYNTHETIC` demo record), **23 columns**.
- **Excluded / unavailable-GMP audit log:** `data/ipo_unavailable_gmp_audit.csv` — **1 row** (`Capital Small Finance Bank IPO`), **17 columns**.
- **Preserved backups (read-only):**
  - `data/ipo_data_backup_20270101.csv` — original 4-row Stage 1 dataset (10 columns)
  - `data/ipo_data_pre_audit_47rows.csv` — pre-audit 47-row snapshot (18 columns)

---

## 1. Primary Dataset: `data/ipo_data.csv` (23 Columns)

The first 10 columns marked **Required (`src/calculations.py`)** are validated by `validate()` on every run of `main.py` and `app.py`. The remaining 13 columns provide pre-computed snapshots and audit metadata.

| # | Column Name | Type | Required by Validator | Allowed Values / Format | Description & Business Meaning |
| --- | --- | --- | --- | --- | --- |
| 1 | `ipo_name` | `string` | Yes | Non-empty, case-insensitive unique | Display name of the IPO (e.g., `Bajaj Housing Finance IPO`). |
| 2 | `company_name` | `string` | Yes | Non-empty string | Legal corporate name of the issuer (e.g., `Bajaj Housing Finance Ltd`). |
| 3 | `issue_price` | `float` | Yes | Numeric, `> 0` (INR ₹) | Final IPO allotment / upper price-band price per equity share. |
| 4 | `gmp` | `float` | Yes | Numeric (`0` or negative allowed; `issue_price + gmp > 0`) | Unofficial Grey Market Premium per share in INR (₹). When trackers reported a range, the conservative lower bound was recorded and the range logged in `gmp_conflict_detail`. |
| 5 | `gmp_observation_date` | `string` | No (Audit) | `YYYY-MM-DD` or `UNAVAILABLE` | Exact calendar date the `gmp` quote was observed (13 `EXACT_DATE` rows). Marked `UNAVAILABLE` when sources only stated an approximate pre-listing window (33 `REAL` rows + 1 `SYNTHETIC` row). |
| 6 | `gmp_date_precision` | `string` | No (Audit) | `EXACT_DATE`, `PRE_LISTING_WINDOW`, `SYNTHETIC` | Distinguishes single-day dated GMP observations from approximate pre-listing windows so timestamp sensitivity can be analyzed honestly. |
| 7 | `estimated_listing_price` | `float` | Derived | `issue_price + gmp` (INR ₹, 2 decimals) | GMP-implied listing price. Recomputed live by `add_calculations()` in `src/calculations.py`. |
| 8 | `actual_listing_price` | `float` | Yes | Numeric, `> 0` (INR ₹) | Actual **NSE opening / listing price** on debut (standardized to NSE open, not BSE open or Day-1 close). |
| 9 | `estimated_gain_pct` | `float` | Derived | `(gmp / issue_price) * 100` (%, 2 decimals) | GMP-implied percentage gain or loss relative to `issue_price`. Recomputed live by `add_calculations()`. |
| 10 | `actual_gain_pct` | `float` | Derived | `((actual_listing_price - issue_price) / issue_price) * 100` (%, 2 decimals) | Actual NSE listing-open percentage gain or loss relative to `issue_price`. Recomputed live by `add_calculations()`. |
| 11 | `error_pct_points` | `float` | Derived | `actual_gain_pct - estimated_gain_pct` (pp, 2 decimals) | Prediction error in **percentage points (pp)**. Positive (`+`) = listed *above* GMP estimate (conservative GMP); negative (`−`) = listed *below* GMP estimate (optimistic GMP). |
| 12 | `listing_date` | `date` | Yes | `YYYY-MM-DD` | Official stock exchange debut date (current `REAL` span: `2023-11-29` to `2024-12-30`). |
| 13 | `subscription_times` | `float` | Yes | Numeric, `>= 0` (multiple `×`) | Consolidated overall IPO subscription multiple (e.g., `63.61` means subscribed 63.61×). |
| 14 | `data_status` | `string` | Yes | `REAL` or `SYNTHETIC` | Core data-integrity flag separating real historical IPOs (46 rows) from fictional demo records (1 row). |
| 15 | `audit_tier` | `string` | No (Audit) | `PARTIALLY_VERIFIED_EXACT_DATE` (13), `PARTIALLY_VERIFIED_PRE_LISTING_WINDOW` (33), `SYNTHETIC_DEMO` (1) | Honest verification tier. `VERIFIED` is intentionally **0** until official NSE/BSE circulars are attached. |
| 16 | `verification_status` | `string` | No (Audit) | `DIRECT_URL_AND_EXACT_GMP_DATE`, `DIRECT_URL_APPROX_GMP_WINDOW`, `SYNTHETIC_DEMO` | Granular verification descriptor matching `audit_tier`. |
| 17 | `source_url_type` | `string` | No (Audit) | `DIRECT_URL` (46), `SYNTHETIC_NA` (1) | Confirms whether `source_url` is a resolved direct publisher URL (0 unresolved Google redirects remain). |
| 18 | `nse_open_check_status` | `string` | No (Audit) | `CROSS_CHECKED_SEARCH` (43), `CORRECTED_FROM_PRESS` (3), `SYNTHETIC_NA` (1) | Tracks whether `actual_listing_price` matched search cross-checks or was corrected from verified press reports (`Akums Drugs`, `Niva Bupa`, `Suraksha Diagnostic`). |
| 19 | `gmp_conflict_flag` | `string` | No (Audit) | `YES` (31), `NO` (15), `SYNTHETIC` (1) | Flags whether conflicting GMP values or wide ranges were observed across trackers/publishers. |
| 20 | `gmp_conflict_detail` | `string` | No (Audit) | Free text or empty (16 blank rows) | Exact documented conflict/range across sources (e.g., `Rs 105 on 2024-12-19 (ipoguru.in) vs Rs 159 (ipomaster.net)`). Blank for 15 `NO`-conflict rows and 1 `SYNTHETIC` row. |
| 21 | `source_domain` | `string` | No (Audit) | Semicolon-separated domains or `N/A (synthetic)` | Human-readable list of domains consulted (e.g., `livemint.com; trendlyne.com`). |
| 22 | `source_url` | `string` | Yes (nullable) | Direct HTTPS URL (blank only for `SYNTHETIC` row) | Resolved direct publisher URL backing the record (46/46 `REAL` rows populated; 1 blank for `Demo IPO`). |
| 23 | `notes` | `string` | Yes (nullable) | Free text | Context such as BSE open price for comparison, Day-1 close, subscription tracker variance, or `[AUDIT CORRECTION: ...]` logs. |

> **Note on derived columns:** Stored values in `estimated_listing_price`, `estimated_gain_pct`, `actual_gain_pct`, and `error_pct_points` are rounded to 2 decimal places for readability in Excel/Git. When Python runs `src/calculations.py`, `add_calculations()` recomputes them at full floating-point precision (maximum rounding difference across all 47 rows: `0.005`).

---

## 2. Unavailable-GMP Audit Log: `data/ipo_unavailable_gmp_audit.csv` (17 Columns)

Stores historical IPOs whose exact final pre-listing GMP could not be verified, preventing guesswork or missing-value pollution inside `data/ipo_data.csv`. Currently holds **1 record**: `Capital Small Finance Bank IPO` (`2024-02-14`, issue ₹468, NSE open ₹430.25, actual gain −8.07%).

| # | Column Name | Type | Description |
| --- | --- | --- | --- |
| 1 | `ipo_name` | `string` | Display name of the excluded IPO. |
| 2 | `company_name` | `string` | Legal issuer name. |
| 3 | `issue_price` | `float` | Final IPO issue price (INR ₹). |
| 4 | `gmp` | `string` | Explicitly marked `UNAVAILABLE` (never guessed). |
| 5 | `gmp_observation_date` | `string` | Explicitly marked `UNAVAILABLE`. |
| 6 | `estimated_listing_price` | `string` | `UNAVAILABLE` because `gmp` is unavailable. |
| 7 | `estimated_gain_pct` | `string` | `UNAVAILABLE` because `gmp` is unavailable. |
| 8 | `actual_listing_price` | `float` | Confirmed NSE opening price (INR ₹). |
| 9 | `actual_gain_pct` | `float` | Actual NSE listing gain/loss % vs. `issue_price`. |
| 10 | `listing_date` | `date` | Exchange listing date (`YYYY-MM-DD`). |
| 11 | `subscription_times` | `float` | Consolidated subscription multiple (`×`). |
| 12 | `data_status` | `string` | `REAL` (actual historical IPO, excluded solely due to missing GMP). |
| 13 | `source_domain` | `string` | Domains consulted (`financialexpress.com; finology.in; snipy.in`). |
| 14 | `source_url` | `string` | Direct resolved publisher URL (`DIRECT_URL`). |
| 15 | `reason_unavailable` | `string` | Audit explanation of why the final pre-listing GMP could not be assigned a numeric value. |
| 16 | `source_url_type` | `string` | `DIRECT_URL` (resolved via HTTP `Location` header). |
| 17 | `audit_tier` | `string` | `UNAVAILABLE`. |

---

## 3. Derived Dashboard Metrics (Computed at Runtime)

These metrics are **not** stored as CSV columns; they are calculated dynamically on the filtered selection inside `src/dashboard_utils.py` (`compute_kpis()`):

| Metric | Formula | Interpretation |
| --- | --- | --- |
| `total_ipos` | Count of filtered rows | Sample size (`n`) in active view (`real_count` + `synthetic_count`). |
| `avg_gmp` | `mean(gmp)` | Average grey market premium in INR (₹). |
| `avg_est_gain_pct` | `mean(estimated_gain_pct)` | Average GMP-implied listing return (%). |
| `avg_actual_gain_pct` | `mean(actual_gain_pct)` | Average realized NSE opening return (%). |
| `bias_pp` | `mean(error_pct_points)` | Signed mean error (`Actual − Estimated`). Near `0` does **not** mean accurate—large `+` and `−` errors can cancel out. |
| `mae_pp` | `mean(|error_pct_points|)` | Mean Absolute Error in pp—typical miss magnitude regardless of direction. |
| `rmse_pp` | `sqrt(mean(error_pct_points²))` | Root Mean Squared Error in pp—penalizes large outliers more heavily than MAE. |
| `directional_accuracy_pct` | `(directional_hits / total_ipos) * 100` | Percentage of IPOs where GMP and actual NSE open agreed on sign (`>0`, `<0`, or `=0`). |
