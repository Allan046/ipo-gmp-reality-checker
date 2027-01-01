# MBA FinTech & Analytics Interview Guide

15 interview questions and crisp, data-backed answers tailored to the **IPO GMP Reality Checker** project. Every figure below comes directly from `data/ipo_data.csv` (46 `REAL` IPOs + 1 `SYNTHETIC` demo record; 29 Nov 2023 – 30 Dec 2024).

---

### Q1. Give me a 60-second elevator pitch of this project.
**Answer:**  
Retail investors in India often chase IPO listing gains using **Grey Market Premium (GMP)**—an unofficial, unregulated quote from informal dealer networks. I built **IPO GMP Reality Checker**, a Python and Streamlit FinTech analytics dashboard that benchmarks GMP-implied expectations against actual **NSE opening listing prices** across **46 real Indian mainboard IPOs** (plus 1 clearly flagged `SYNTHETIC` demo record and 1 excluded `UNAVAILABLE` record). While average bias looks tiny (**+0.62 pp**), individual listing-day misses average **12.80 pp (MAE)** with a **76.1% directional hit rate (35/46)**—showing GMP is a noisy sentiment indicator rather than a reliable price forecast.

---

### Q2. What business problem does your project solve?
**Answer:**  
Media coverage of IPOs suffers from **headline and survivorship bias**—celebrating multibagger debuts like *Tata Technologies* (+140.00%) or *Unicommerce eSolutions* (+117.59%) while glossing over discount listings (**9 of 46** in my sample) and stale or conflicting GMP quotes. My tool gives analysts and retail investors an auditable, bias-aware view of **error magnitude**, **directional accuracy**, **source dispersion**, and **data provenance**—separating real market evidence from demo records.

---

### Q3. Why do you measure *both* Average Bias and MAE / RMSE instead of just one "accuracy" number?
**Answer:**  
Because **positive and negative errors cancel out**. In my 46 `REAL` IPOs, Average Bias (`Actual − Estimated`) is only **+0.62 pp**—which would make GMP look near-perfect if quoted alone! Yet **Mean Absolute Error (MAE)** is **12.80 pp** and **RMSE** is **18.54 pp** (median absolute error **11.57 pp**). RMSE exceeds MAE by ~5.7 pp because of large tail misses like *Unicommerce eSolutions* (+66.67 pp), *Tata Technologies* (+59.60 pp), and *Arkade Developers* (−29.69 pp). Pairing Bias + MAE + RMSE + Directional Hit Rate gives an honest, institutional-grade picture.

---

### Q4. How do you define "GMP Prediction Accuracy" (Directional Hit Rate)?
**Answer:**  
For each IPO, I classify both `estimated_gain_pct` and `actual_gain_pct` into three sign buckets: positive (`> 0`), flat (`= 0`), or negative (`< 0`). A **Hit** occurs when both share the same bucket. Across 46 `REAL` IPOs, GMP scored **35/46 = 76.1%**. Crucially, I never invent an arbitrary formula like `100% − MAE` without labeling it; Directional Hit Rate is a standard financial forecasting metric, and I always display **MAE** beside it.

---

### Q5. Does higher GMP correlate with higher actual listing gain? What about subscription?
**Answer:**  
Yes, **in direction and ranking**, though with wide error bars. Across the 46 `REAL` IPOs:
- Pearson correlation between **Estimated Gain % (GMP)** and **Actual Gain %** is **`r = 0.876`** (strong positive relationship).
- Correlation between **Subscription Multiple (×)** and **Actual Gain %** is **`r = 0.568`** (moderate positive relationship).
However, high correlation does not mean low error—for example, *Arkade Developers* (106.83× subscribed, +66.41% est.) still missed its GMP estimate by **−29.69 pp**, and *Northern Arc Capital* (110.91× subscribed, +60.84% est.) missed by **−27.76 pp**.

---

### Q6. How did you handle missing or unverifiable data?
**Answer:**  
I followed a **zero-fabrication rule**. When auditing *Capital Small Finance Bank IPO* (`2024-02-14`), reports said its early ~₹30 GMP was *"largely wiped out"* before listing without giving an exact verified rupee figure. Rather than guessing `0` or using a stale `30`, I quarantined it in a separate file—`data/ipo_unavailable_gmp_audit.csv`—with `gmp = UNAVAILABLE` and documented the reason. Similarly, for 33 `REAL` IPOs lacking a confirmed single-day quote date, `gmp_observation_date` is explicitly marked `UNAVAILABLE` (`PRE_LISTING_WINDOW`), never back-filled with an assumed T-1 date.

---

### Q7. Tell me about a data quality bug you actually caught during auditing.
**Answer:**  
Cross-checking listing prices against *LiveMint* and *Business Standard* caught **three real NSE-opening-price errors** from secondary tracker feeds:
1. **Akums Drugs & Pharmaceuticals:** Initially recorded as `₹796.35` (near its ~₹797 intraday high); corrected to **`₹725.00`** (confirmed NSE & BSE open).
2. **Niva Bupa Health Insurance:** Initially `₹75.00`; corrected to **`₹78.14`** (confirmed NSE open; BSE was ₹78.50).
3. **Suraksha Diagnostic:** Initially `₹437.00` (which was BSE open); corrected to **`₹438.00`** (confirmed NSE open).
After those three fixes, `REAL` Avg Actual Gain shifted from `+30.50%` → **`+30.36%`**, MAE moved from `12.49 pp` → **`12.80 pp`**, and RMSE from `18.37 pp` → **`18.54 pp`**. Every change was logged inside `notes` and `data/DATA_QUALITY_REPORT.md` while keeping the pre-audit CSV snapshot intact.

---

### Q8. Why did you keep a `SYNTHETIC` demo row in your dataset?
**Answer:**  
To **test and demonstrate data-integrity controls**. In real FinTech teams, staging/test records occasionally leak into analytics tables. Keeping `Demo IPO` explicitly flagged `data_status = SYNTHETIC` lets the dashboard prove it can: (a) badge and hatch synthetic bars in amber (`[DEMO]`), (b) display a live integrity warning banner when synthetic data enters KPIs, and (c) exclude it in one click via the `REAL IPOs Only` filter (which shifts `n` from 47 to 46 and Directional Accuracy from 76.6% to 76.1%).

---

### Q9. Why did your `EXACT_DATE` subset (n = 13) have higher MAE (19.89 pp) than the `PRE_LISTING_WINDOW` subset (n = 33, MAE 10.01 pp)?
**Answer:**  
That is a classic **selection effect**, not a date-quality flaw. **12 of the 13 `EXACT_DATE` IPOs** also carry `gmp_conflict_flag = YES`, because major high-buzz, high-volatility listings (*Tata Technologies*, *Unicommerce*, *Brainbees/FirstCry*, *Waaree Energies*, *One MobiKwik*, *IGI*) attracted dated multi-outlet coverage. Their average actual gain is **+46.27%** versus **+24.10%** for the `PRE_LISTING_WINDOW` group—bigger moves naturally produce larger percentage-point deviations.

---

### Q10. Why do 31 of 46 `REAL` IPOs have `gmp_conflict_flag = YES`—and why does that subset actually show higher directional accuracy (80.6% vs. 66.7%)?
**Answer:**  
GMP has no centralized exchange, so cross-source conflict is normal (e.g., *IGI* on `2024-12-19`: ₹105 vs. ₹159, a 51% spread; *Brainbees/FirstCry*: ₹20 on Aug 12 vs. ₹55–₹87 on Aug 13). Interestingly, the `YES` subset averages **+38.26%** actual gain (80.6% hit rate, 25/31) vs. **+14.04%** for `NO` (66.7%, 10/15). Why? High-demand, clearly bullish IPOs attract more tracker articles—raising the chance of seeing two different quotes—whereas muted IPOs near 0% sit right on the positive/negative boundary where small misses flip the sign.

---

### Q11. Why did you standardize on NSE opening price instead of Day-1 closing price?
**Answer:**  
GMP specifically attempts to forecast **listing discovery / debut price**, not full-day secondary-market trading influenced by intraday momentum, upper circuits, or institutional profit-booking. Mixing open and close prices corrupts the test—for example, *Hyundai Motor India* opened at **₹1,934** (−1.33%) but closed at **₹1,819.60** (−7.16%), while *Afcons Infrastructure* opened at **₹426** (−7.99%) and closed at **₹474.20** (+2.42%).

---

### Q12. Why did you label **0 records** as `VERIFIED`?
**Answer:**  
Integrity over vanity metrics. While **47/47** real publisher URLs (46 main + 1 unavailable audit) were resolved from Google redirects to direct links and cross-checked across financial press, I have **not** yet attached official **NSE/BSE listing circulars / historical exchange CSVs**, and 33 rows still lack an exact T-1 GMP date. Labeling them `PARTIALLY_VERIFIED` accurately communicates audit maturity and gives a clear roadmap to promote them to `VERIFIED`.

---

### Q13. How did you design the Python architecture for maintainability?
**Answer:**  
I separated concerns across three layers:
1. **`src/calculations.py`** — Single source of truth for schema validation (`validate()`), formulas (`add_calculations()`), and loading (`load_data()`), shared by both the CLI (`main.py`) and dashboard (`app.py`) so math can never diverge.
2. **`src/dashboard_utils.py`** — Pure presentation helpers, KPI aggregation (`compute_kpis()`), and Plotly chart factories that can be smoke-tested independently without launching a browser.
3. **`app.py` + `.streamlit/config.toml`** — Thin Streamlit UI layer using `file_mtime`-keyed `@st.cache_data` so edits to `data/ipo_data.csv` refresh automatically, while all existing working files stay untouched.

---

### Q14. What are the biggest limitations of your study?
**Answer:**  
Four main ones: (1) **Bull-market regime** — the Nov 2023 – Dec 2024 window had 35 positive vs. 9 discount listings; results could weaken sharply in a downturn. (2) **Unofficial OTC quotes** — GMP can drift intraday and lacks an official tape. (3) **Conservative lower-bound rule** — using lower bounds when trackers reported ranges can slightly increase positive surprise bias (`Actual − Est`). (4) **No market-beta control** — I do not yet adjust for Nifty 50 moves between subscription close and listing morning.

---

### Q15. If you had 2 more weeks to upgrade this into a production FinTech tool, what would you build next?
**Answer:**  
1. **Official exchange verification pipeline:** Pull official NSE pre-open equilibrium listing prices to promote `PARTIALLY_VERIFIED` rows to `VERIFIED`.
2. **Daily T-n GMP time series:** Capture daily quotes from Day 1 of bidding through listing morning to measure **GMP decay/momentum** and test whether T-1 GMP beats Peak GMP.
3. **Market-beta & regression model:** Add Nifty 50 / sector index return between allotment and listing, plus QIB/NII/RII subscription breakdown, to test whether a simple multi-factor model beats raw GMP out-of-sample.
4. **Hardened validation & `pytest`:** Close the minor validator gaps documented in `DATA_LIMITATIONS.md` (blank `actual_listing_price`, `inf` checks, case-insensitive `data_status`, and header-only CSV guard) with automated unit tests.
