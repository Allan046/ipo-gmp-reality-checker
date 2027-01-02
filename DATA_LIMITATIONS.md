# Data Limitations & Verification Transparency

This document explicitly details the methodological, data-source, and statistical limitations of the **IPO GMP Reality Checker** dataset (`data/ipo_data.csv` and `data/ipo_unavailable_gmp_audit.csv`). A core goal of this portfolio project is **intellectual honesty**—never disguising unofficial estimates as exchange-grade facts.

---

## 1. Fundamental Limitations of Grey Market Premium (GMP)

1. **Unregulated, Over-the-Counter (OTC) Market:**
   GMP is **not** regulated by SEBI and has no centralized order book, clearinghouse, or official closing tape. Prices reflect informal bilateral quotes among grey-market dealers and can be thin, illiquid, or manipulated.
2. **Rapid Intraday & Pre-Listing Drift:**
   Sentiment shifts sharply between IPO open, final subscription day, allotment finalization, and listing morning—especially if broader indices move or anchor sentiment cools (e.g., *Popular Vehicles & Services* peaked at ₹28–₹30 early and tapered to ₹0–₹2; *Western Carriers* dropped from ₹58–₹59 to ₹10–₹20; *Afcons Infrastructure* briefly dipped to −₹3 on Oct 31/Nov 1 before rebounding to ₹15 on Nov 3).
3. **Conservative Lower-Bound Rule Introduces Slight Asymmetry:**
   When sources published a GMP range (e.g., ₹402–₹440 for *Tata Technologies*, ₹33–₹65 for *Manba Finance*, ₹40–₹76 for *Allied Blenders*), this dataset deliberately logged the **conservative lower bound** rather than inventing an average. While honest and reproducible, taking lower bounds can slightly raise positive-surprise bias (`Actual − Estimated`) for range-reported issues.

---

## 2. Cross-Source GMP Conflicts (`31 / 46 REAL` IPOs Flagged)

Conflicting GMP quotes across websites are documented explicitly via `gmp_conflict_flag = YES` and `gmp_conflict_detail`.

### Summary: Conflict vs. No-Conflict Subsets (`REAL`, n = 46)

| Subset | Count | Avg Est. Gain | Avg Actual Gain | Avg Bias (pp) | MAE (pp) | RMSE (pp) | Dir. Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `gmp_conflict_flag = YES` | **31** | +35.88% | +38.26% | +2.39 pp | 13.64 pp | 20.58 pp | 80.6% (25/31) |
| `gmp_conflict_flag = NO` | **15** | +17.08% | +14.04% | −3.04 pp | 11.07 pp | 13.37 pp | 66.7% (10/15) |

*Interpretation:* Higher-profile, heavily oversubscribed IPOs attract more tracker coverage, which naturally surfaces more cross-source disagreements (`YES` rows average +38.26% actual gain vs. +14.04% for `NO` rows). `NO` does **not** prove consensus—it simply means fewer competing quotes appeared in the checked sources.

### Largest Documented Cross-Source Spreads
- **International Gemmological Institute (IGI) IPO:** ₹105 on `2024-12-19` (`ipoguru.in`) vs. ₹159 (`ipomaster.net`) — a **51%** spread.
- **Brainbees Solutions (FirstCry) IPO:** ₹20 on `2024-08-12` (`ipoguru.in`) vs. ₹55–₹87 on listing morning `2024-08-13` (`finology.in` / `ipogreymarketpremium.com`).
- **Allied Blenders and Distillers IPO:** ₹40–₹76 wide pre-listing range.
- **Manba Finance IPO:** ₹33–₹65 wide pre-listing range.
- **Go Digit General Insurance IPO:** ₹15–₹30 pre-listing range.
- **Hyundai Motor India IPO:** ₹48 on `2024-10-21` (`ipomaster.net`) vs. ₹62–₹70 cited elsewhere.
- **Gopal Snacks IPO:** ₹25–₹41 pre-listing range.
- **Unicommerce eSolutions IPO:** ₹55–₹64 on `2024-08-12/13` vs. ₹40–₹50+ cited earlier.

---

## 3. Timestamp & Observation-Date Precision

A rigorous event study needs a standardized quote timestamp (e.g., **T-1 close**, the evening before listing). In the current dataset:

| Precision Tag | Count | Avg Bias (pp) | MAE (pp) | RMSE (pp) | Dir. Accuracy |
| --- | ---: | ---: | ---: | ---: | ---: |
| `EXACT_DATE` | **13** | +10.51 pp | 19.89 pp | 28.33 pp | 76.9% (10/13) |
| `PRE_LISTING_WINDOW` (`gmp_observation_date = UNAVAILABLE`) | **33** | −3.28 pp | 10.01 pp | 12.77 pp | 75.8% (25/33) |

- **12 of the 13 `EXACT_DATE` rows** also carry `gmp_conflict_flag = YES`, largely because the biggest, most volatile listings drew dated coverage from multiple financial outlets (e.g., *Tata Technologies*, *Unicommerce*, *Brainbees/FirstCry*, *Waaree Energies*, *One MobiKwik*).
- That explains why the `EXACT_DATE` subset shows **higher MAE (19.89 pp)** than the `PRE_LISTING_WINDOW` subset (10.01 pp)—a **selection effect**, not evidence that exact dates are less accurate.

---

## 4. Verification Status & Honest Audit Tiers

This project deliberately refuses to label records `VERIFIED` without primary exchange documentation:

| Audit Tier | Count | Current Evidence | What Is Still Missing |
| --- | ---: | --- | --- |
| **`VERIFIED`** | **0** | None yet. | Direct official **NSE/BSE listing circulars / historical CSVs** confirming exact opening price + standardized T-1 GMP date + resolved conflict policy. |
| **`PARTIALLY_VERIFIED_EXACT_DATE`** | **13** | Resolved direct publisher URL + NSE open cross-checked via financial press + exact `gmp_observation_date`. | Official NSE circular attachment; single-source conflict standardization. |
| **`PARTIALLY_VERIFIED_PRE_LISTING_WINDOW`** | **33** | Resolved direct publisher URL + NSE open cross-checked via financial press. | Exact single-day `gmp_observation_date` (`UNAVAILABLE`) + official NSE circular attachment. |
| **`UNAVAILABLE`** | **1** | Logged in `data/ipo_unavailable_gmp_audit.csv` (`Capital Small Finance Bank IPO`) with direct Financial Express URL. | Final pre-listing GMP was wiped out with no exact rupee quote reported; excluded from numeric stats. |
| **`SYNTHETIC_DEMO`** | **1** | `Demo IPO` in `data/ipo_data.csv`. | Non-real practice record; **must** be filtered out for real-market analysis. |

- **Direct URL resolution:** All **47 / 47** real source URLs (46 main + 1 unavailable log) were resolved from Google grounding redirects to direct publisher URLs using HTTP `Location` headers only (`allow_redirects=False`). No destination web pages were scraped.
- **Documented NSE opening-price corrections:** Cross-checking caught and corrected **3 real errors** caused by intraday-high or BSE-vs-NSE mix-ups:
  1. `Akums Drugs and Pharmaceuticals IPO`: `₹796.35` → **`₹725.00`** (intraday high was ~₹797)
  2. `Niva Bupa Health Insurance IPO`: `₹75.00` → **`₹78.14`** (BSE open was ₹78.50)
  3. `Suraksha Diagnostic IPO`: `₹437.00` → **`₹438.00`** (BSE open ₹437.00 was swapped with NSE)

---

## 5. Exchange Basis, Sample Period & Statistical Caveats

1. **NSE Opening Price vs. Day-1 Close:**
   All `actual_listing_price` entries target the **NSE pre-open listing price**, *not* BSE open or Day-1 closing price. Day-1 moves can diverge dramatically (e.g., *Hyundai Motor India* opened ₹1,934 and closed ₹1,819.60; *Afcons Infrastructure* opened ₹426 and closed ₹474.20; *One MobiKwik* opened ₹440 and closed ₹528).
2. **Bull-Market Regime Concentration:**
   All 46 `REAL` IPOs listed between **29 November 2023 and 30 December 2024**, a predominantly strong Indian primary-market cycle (**35 positive**, **2 flat**, **9 discount**). Error magnitude and downside hit rate may differ sharply in bear or high-volatility regimes.
3. **Zero vs. Positive Directional Edge Case:**
   `compute_kpis()` classifies returns into three sign buckets (`> 0`, `< 0`, `= 0`). A tiny positive GMP (e.g., +₹1 or +₹3) paired with a flat listing (`0%`, as in *Ola Electric*) counts as a directional **Miss**. Similarly, *Suraksha Diagnostic* (`GMP = 0`, actual `−0.68%` post-audit at NSE open ₹438.00; pre-audit note previously said `−0.91%` at ₹437.00) and *Carraro India* (`GMP = 0`, actual `−7.53%`) count as **Misses**.
4. **Mainboard Only (No SME IPOs):**
   SME IPOs exhibit different lot sizes, liquidity, and circuit rules and are intentionally excluded from this dataset.
5. **Known Validator Edge Cases in `src/calculations.py`:**
   - Blank `actual_listing_price` or `subscription_times` cells are not flagged as errors (they silently become `NaN`).
   - Header-only CSVs pass validation with 0 rows.
   - Text values like `"inf"` or `"-inf"` can pass numeric positivity checks (`> 0`).
   - `data_status` is checked case-sensitively without trimming whitespace.
   *(Documented without altering the existing `src/calculations.py` file.)*
6. **Subscription Count Nuance:**
   Real-time subscription trackers occasionally differ slightly from final consolidated exchange figures (e.g., *Bajaj Housing Finance*: `67.43x` peak live feed vs. `63.61x` official consolidated close; *Northern Arc Capital*: `110.91x` vs. PTI `110.71x`). Consolidated numbers are used where identified.
