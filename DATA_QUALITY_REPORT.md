# IPO GMP Reality Checker — Data Quality & Audit Report

**Audit timestamp:** 2027-01-01 07:18 UTC  
**Main dataset:** `data/ipo_data.csv` (46 `REAL` + 1 `SYNTHETIC` = 47 rows)  
**Unavailable-GMP log:** `data/ipo_unavailable_gmp_audit.csv` (1 `REAL` row excluded from numeric stats)  
**Preserved backups:**
- `data/ipo_data_backup_20270101.csv` — original 4-row Stage 1 dataset (untouched)
- `data/ipo_data_pre_audit_47rows.csv` — pre-audit 47-row snapshot (untouched)

---

## 1. Honest Verification Summary (No Overclaiming)

| Audit Tier | Count | Definition |
| --- | ---: | --- |
| **Verified (`VERIFIED`)** | **0** | Requires direct official NSE/BSE listing circular + exact T-1 GMP date + zero unresolved conflicts. Not claimed yet because automated access to official NSE circulars is not attached. |
| **Partially Verified — Exact GMP Date** | **13** | Direct resolved publisher URL + NSE open price cross-checked via financial press/search + exact single-day `gmp_observation_date`. |
| **Partially Verified — Pre-Listing Window** | **33** | Direct resolved publisher URL + NSE open price cross-checked via financial press/search, **but** `gmp_observation_date` is `UNAVAILABLE` (only approximate pre-listing window known). |
| **Unavailable (`UNAVAILABLE`)** | **1** | `Capital Small Finance Bank IPO` — exact final pre-listing GMP could not be verified, so excluded from numeric CSV rather than guessed. |
| **Synthetic Demo (`SYNTHETIC_DEMO`)** | **1** | `Demo IPO` — non-real practice record preserved for dashboard separation testing. |

### URL Resolution Summary
- **Direct publisher URLs resolved (`DIRECT_URL`):** **46 / 46** in `ipo_data.csv` (+ **1 / 1** in `ipo_unavailable_gmp_audit.csv` = **47 / 47** real URLs resolved).
- **Unresolved Google redirects:** **0** (the 4 redirects that returned HTTP 404 were replaced with newly searched, resolved LiveMint/Business Standard direct URLs).
- **Method:** HTTP `HEAD` (`allow_redirects=False`) reading only the `Location` header — no destination sites were scraped or bypassed.

---

## 2. Documented Numerical Corrections (Evidence-Backed Only)

Only **3** numeric values were changed, each backed by LiveMint / Business Standard listing-day confirmation of **NSE vs BSE opening prices**:

| IPO Name | Field | Old Value | New Value | Evidence |
| --- | --- | ---: | ---: | --- |
| Akums Drugs and Pharmaceuticals IPO | `actual_listing_price` | ₹796.35 | **₹725.00** | LiveMint & Business Standard confirm NSE & BSE open price ₹725.00 on 2024-08-06 (`~₹797` was intraday high). |
| Niva Bupa Health Insurance IPO | `actual_listing_price` | ₹75.00 | **₹78.14** | LiveMint confirms NSE open price ₹78.14 on 2024-11-14 (BSE open ₹78.50). |
| Suraksha Diagnostic IPO | `actual_listing_price` | ₹437.00 | **₹438.00** | LiveMint confirms NSE open price ₹438.00 on 2024-12-06 (BSE open ₹437.00 — previously swapped). |

*All other 44 rows' numeric values (`issue_price`, `gmp`, `actual_listing_price`, `subscription_times`) remain unchanged.*

---

## 3. Post-Audit Empirical Metrics (`REAL IPOs Only`, n = 46)

- **Outcome distribution:** **35** positive listings (`>0%`), **2** flat (`0%`), **9** discount listings (`<0%`)
- **Average GMP:** ₹131.59 (Avg Estimated Gain: **+29.75%**)
- **Average Actual Listing Gain (NSE Open):** **+30.36%**
- **Average Error Bias (Actual − Estimated):** **+0.62 pp**
- **Directional Hit Rate:** **76.1%** (35/46)
- **Mean Absolute Error (MAE):** **12.80 pp**
- **Root Mean Squared Error (RMSE):** **18.54 pp**

---

## 4. Exact GMP Observation Date Subset (13 IPOs)

| IPO Name | Listing Date | GMP Obs. Date | GMP (₹) | NSE Open (₹) | Cross-Source Conflict? |
| --- | --- | --- | ---: | ---: | --- |
| Hyundai Motor India IPO | 2024-10-22 | 2024-10-21 | ₹48.00 | ₹1934.00 | YES |
| IREDA IPO | 2023-11-29 | 2023-11-28 | ₹11.00 | ₹50.00 | YES |
| Tata Technologies IPO | 2023-11-30 | 2023-11-29 | ₹402.00 | ₹1200.00 | YES |
| Bharti Hexacom IPO | 2024-04-12 | 2024-04-12 | ₹93.00 | ₹755.00 | YES |
| Indegene IPO | 2024-05-13 | 2024-05-13 | ₹290.00 | ₹655.00 | YES |
| Ola Electric Mobility IPO | 2024-08-09 | 2024-08-08 | ₹3.00 | ₹76.00 | NO |
| Brainbees Solutions (FirstCry) IPO | 2024-08-13 | 2024-08-13 | ₹55.00 | ₹651.00 | YES |
| Unicommerce eSolutions IPO | 2024-08-13 | 2024-08-12 | ₹55.00 | ₹235.00 | YES |
| Waaree Energies IPO | 2024-10-28 | 2024-10-27 | ₹1275.00 | ₹2500.00 | YES |
| Afcons Infrastructure IPO | 2024-11-04 | 2024-11-03 | ₹15.00 | ₹426.00 | YES |
| Vishal Mega Mart IPO | 2024-12-18 | 2024-12-17 | ₹22.00 | ₹104.00 | YES |
| One MobiKwik Systems IPO | 2024-12-18 | 2024-12-17 | ₹165.00 | ₹440.00 | YES |
| International Gemmological Institute (IGI) IPO | 2024-12-20 | 2024-12-19 | ₹105.00 | ₹510.00 | YES |

---

## 5. Cross-Source GMP Conflicts Flagged (31 of 46 `REAL` IPOs)

GMP is an unregulated OTC quote; conflicting figures across trackers are **expected** and explicitly flagged in `gmp_conflict_flag` / `gmp_conflict_detail`:

| IPO Name | Recorded GMP | GMP Obs. Date | Documented Conflict / Range |
| --- | ---: | --- | --- |
| Bajaj Housing Finance IPO | ₹72.00 | UNAVAILABLE | Rs 72-74 across post-bidding trackers (Rs 73 reported on other sites; original CSV Rs 72) |
| Hyundai Motor India IPO | ₹48.00 | 2024-10-21 | Rs 48 on 2024-10-21 (ipomaster.net) vs Rs 62-70 reported elsewhere pre-listing |
| Swiggy IPO | ₹1.00 | UNAVAILABLE | Rs 1 (original CSV) vs flat-to-Rs 2 pre-listing (finology.in) |
| IREDA IPO | ₹11.00 | 2023-11-28 | Rs 11 on 2023-11-28 vs Rs 8.50-12.50 on listing day 2023-11-29 (LiveMint) |
| Tata Technologies IPO | ₹402.00 | 2023-11-29 | Rs 402-440 around 2023-11-29/30 (LiveMint); conservative lower bound Rs 402 used |
| Jyoti CNC Automation IPO | ₹38.00 | UNAVAILABLE | Rs 38-39 pre-listing across trackers |
| Gopal Snacks IPO | ₹25.00 | UNAVAILABLE | Rs 25-41 pre-listing (finology.in vs LiveMint); lower bound Rs 25 used |
| Popular Vehicles and Services IPO | ₹2.00 | UNAVAILABLE | Peaked Rs 28-30 early; tapered to Rs 0-2 at close (Rs 2 used) |
| Bharti Hexacom IPO | ₹93.00 | 2024-04-12 | Rs 93 on 2024-04-12 vs Rs 93-98 around 2024-04-10/11 (LiveMint) |
| Indegene IPO | ₹290.00 | 2024-05-13 | Rs 290 (LiveMint, May 11-13) vs peak Rs 246-260 (finology.in) |
| Aadhar Housing Finance IPO | ₹55.00 | UNAVAILABLE | Rs 55-70 pre-listing (finology.in / LiveMint); lower bound Rs 55 used |
| TBO Tek IPO | ₹529.00 | UNAVAILABLE | Rs 529-550 pre-listing (finology.in / LiveMint); lower bound Rs 529 used |
| Go Digit General Insurance IPO | ₹15.00 | UNAVAILABLE | Rs 15-30 pre-listing (finology.in / Financial Express); lower bound Rs 15 used |
| Awfis Space Solutions IPO | ₹125.00 | UNAVAILABLE | Rs 125-127 pre-listing across trackers |
| Stanley Lifestyles IPO | ₹170.00 | UNAVAILABLE | Rs 170-173 pre-listing across trackers |
| Allied Blenders and Distillers IPO | ₹40.00 | UNAVAILABLE | Rs 40-76 wide pre-listing range (finology.in / LiveMint); lower bound Rs 40 used |
| Emcure Pharmaceuticals IPO | ₹333.00 | UNAVAILABLE | Rs 333-345 pre-listing (India Today / LiveMint); lower bound Rs 333 used |
| Brainbees Solutions (FirstCry) IPO | ₹55.00 | 2024-08-13 | Rs 20 on 2024-08-12 (ipoguru.in) vs Rs 55-87 on 2024-08-13 morning (finology/ipogreymarketpremium) |
| Unicommerce eSolutions IPO | ₹55.00 | 2024-08-12 | Rs 55-64 on 2024-08-12/13 (Upstox/TimesNowHindi) vs Rs 40-50+ earlier (finology.in) |
| Premier Energies IPO | ₹480.00 | UNAVAILABLE | Rs 480-485 around 2024-09-02/03 (LiveMint / ET) |
| Arkade Developers IPO | ₹85.00 | UNAVAILABLE | Rs 85-86 pre-listing across trackers |
| Western Carriers (India) IPO | ₹10.00 | UNAVAILABLE | Peaked Rs 58-59; tapered to Rs 10-20 before listing (lower bound Rs 10 used) |
| Manba Finance IPO | ₹33.00 | UNAVAILABLE | Rs 33-65 wide pre-listing range (finology.in / ipoanalytix.com); lower bound Rs 33 used |
| KRN Heat Exchanger IPO | ₹230.00 | UNAVAILABLE | Rs 230-239 pre-listing (finology.in) |
| Waaree Energies IPO | ₹1275.00 | 2024-10-27 | Rs 1,275 on 2024-10-27 vs Rs 1,295 on 2024-10-28 (ipomaster.net) |
| Afcons Infrastructure IPO | ₹15.00 | 2024-11-03 | Rs 15 on 2024-11-03 vs brief -Rs 3 dip on Oct 31/Nov 1 (ipomaster.net) |
| Niva Bupa Health Insurance IPO | ₹1.00 | UNAVAILABLE | Rs 1-3 pre-listing (ipomaster.net); lower bound Rs 1 used |
| Vishal Mega Mart IPO | ₹22.00 | 2024-12-17 | Rs 22 on 2024-12-17/18 (LiveMint) vs Rs 16 earlier (finology.in) |
| One MobiKwik Systems IPO | ₹165.00 | 2024-12-17 | Rs 165 on 2024-12-17 vs Rs 158-160 on listing day 2024-12-18 (ipomaster/ipowatch/finology) |
| International Gemmological Institute (IGI) IPO | ₹105.00 | 2024-12-19 | Rs 105 on 2024-12-19 (ipoguru.in) vs Rs 159 (ipomaster.net) — 51% cross-source spread |
| Ventive Hospitality IPO | ₹70.00 | UNAVAILABLE | Rs 70-80 pre-listing (ipomaster.net); lower bound Rs 70 used |

---

## 6. Records Still Requiring Manual Verification

1. **All 46 `REAL` IPOs — Official Exchange Confirmation:** Open NSE India historical equity/IPO listing records (or BSE/NSE listing circulars) to confirm the exact pre-open equilibrium **NSE listing price** and promote records from `PARTIALLY_VERIFIED` to `VERIFIED`.
2. **1 `UNAVAILABLE` Record (`data/ipo_unavailable_gmp_audit.csv`):**
   - **Capital Small Finance Bank IPO** (`2024-02-14`) — check archived daily GMP logs (`2024-02-12` / `2024-02-13`) if you want a numeric T-1 quote; currently excluded rather than guessed.
3. **33 `PRE_LISTING_WINDOW` IPOs Missing an Exact `gmp_observation_date`:**
- **Bajaj Housing Finance IPO** (2024-09-16) — recorded GMP ₹72.00 (conflict noted)
- **Swiggy IPO** (2024-11-13) — recorded GMP ₹1.00 (conflict noted)
- **Jyoti CNC Automation IPO** (2024-01-16) — recorded GMP ₹38.00 (conflict noted)
- **Jana Small Finance Bank IPO** (2024-02-14) — recorded GMP ₹50.00 (single quote seen)
- **Gopal Snacks IPO** (2024-03-14) — recorded GMP ₹25.00 (conflict noted)
- **Popular Vehicles and Services IPO** (2024-03-19) — recorded GMP ₹2.00 (conflict noted)
- **Aadhar Housing Finance IPO** (2024-05-15) — recorded GMP ₹55.00 (conflict noted)
- **TBO Tek IPO** (2024-05-15) — recorded GMP ₹529.00 (conflict noted)
- **Go Digit General Insurance IPO** (2024-05-23) — recorded GMP ₹15.00 (conflict noted)
- **Awfis Space Solutions IPO** (2024-05-30) — recorded GMP ₹125.00 (conflict noted)
- **Le Travenues Technology (ixigo) IPO** (2024-06-18) — recorded GMP ₹30.00 (single quote seen)
- **Stanley Lifestyles IPO** (2024-06-28) — recorded GMP ₹170.00 (conflict noted)
- **Allied Blenders and Distillers IPO** (2024-07-02) — recorded GMP ₹40.00 (conflict noted)
- **Emcure Pharmaceuticals IPO** (2024-07-10) — recorded GMP ₹333.00 (conflict noted)
- **Bansal Wire Industries IPO** (2024-07-10) — recorded GMP ₹70.00 (single quote seen)
- **Akums Drugs and Pharmaceuticals IPO** (2024-08-06) — recorded GMP ₹170.00 (single quote seen)
- **Ceigall India IPO** (2024-08-08) — recorded GMP ₹25.00 (single quote seen)
- **Premier Energies IPO** (2024-09-03) — recorded GMP ₹480.00 (conflict noted)
- **Gala Precision Engineering IPO** (2024-09-09) — recorded GMP ₹260.00 (single quote seen)
- **Northern Arc Capital IPO** (2024-09-24) — recorded GMP ₹160.00 (single quote seen)
- **Arkade Developers IPO** (2024-09-24) — recorded GMP ₹85.00 (conflict noted)
- **Western Carriers (India) IPO** (2024-09-24) — recorded GMP ₹10.00 (conflict noted)
- **Manba Finance IPO** (2024-09-30) — recorded GMP ₹33.00 (conflict noted)
- **KRN Heat Exchanger IPO** (2024-10-03) — recorded GMP ₹230.00 (conflict noted)
- **Sagility India IPO** (2024-11-12) — recorded GMP ₹0.30 (single quote seen)
- **Acme Solar Holdings IPO** (2024-11-13) — recorded GMP ₹10.00 (single quote seen)
- **Niva Bupa Health Insurance IPO** (2024-11-14) — recorded GMP ₹1.00 (conflict noted)
- **NTPC Green Energy IPO** (2024-11-27) — recorded GMP ₹1.00 (single quote seen)
- **Suraksha Diagnostic IPO** (2024-12-06) — recorded GMP ₹0.00 (single quote seen)
- **Sai Life Sciences IPO** (2024-12-18) — recorded GMP ₹19.00 (single quote seen)
- **Inventurus Knowledge Solutions IPO** (2024-12-19) — recorded GMP ₹405.00 (single quote seen)
- **Carraro India IPO** (2024-12-30) — recorded GMP ₹0.00 (single quote seen)
- **Ventive Hospitality IPO** (2024-12-30) — recorded GMP ₹70.00 (conflict noted)
4. **High-Dispersion GMP Conflicts to Standardize on One Primary Tracker (e.g., T-1 evening):**
   - **International Gemmological Institute (IGI) IPO** (`₹105` vs `₹159` — 51% spread)
   - **Brainbees Solutions (FirstCry) IPO** (`₹20` on Aug 12 vs `₹55–₹87` on Aug 13)
   - **Manba Finance IPO** (`₹33–₹65` range)
   - **Allied Blenders and Distillers IPO** (`₹40–₹76` range)
   - **Go Digit General Insurance IPO** (`₹15–₹30` range)
   - **Gopal Snacks IPO** (`₹25–₹41` range)
