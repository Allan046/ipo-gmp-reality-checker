# IPO Master Database — Year-by-Year Reconciliation Log

**Last updated:** 2027-01-02 (Phase 2.5 — Upcoming IPO Watchlist & Regulatory Pipeline Population)  
**Active master file:** `data/ipo_master.csv` (**70 total rows**: **69 `REAL`** + **1 `SYNTHETIC` `Demo IPO`**).  
**All IPOs (2020+) section:** **69 rows** (excludes `Bajaj Energy IPO`, a pre-2020 lapsed 2019 filing kept strictly under **Postponed / Withdrawn**).  
**Preserved legacy file:** `data/ipo_data.csv` (47 rows, untouched, read-only).

---

## Dashboard Category Counts (as of 2027-01-02 IST)

| Section | Count | Notes |
| --- | ---: | --- |
| **All IPOs (2020+)** | **69** | Excludes pre-2020 lapsed `Bajaj Energy` (2019 filing) |
| **Historical IPOs** | **48** | 46 legacy `REAL` + `Capital Small Finance Bank IPO` (`GMP: Not Available`) + `Demo IPO` (`SYNTHETIC`) |
| **Mainboard IPOs** | **68** | 47 historical `REAL` + 21 Phase 2.5 Mainboard records (incl. `Bajaj Energy`) |
| **SME IPOs** | **1** | `Nexa Defence (I) IPO` (NSE Emerge) |
| **Open IPOs** | **0** | Verified Saturday 2 Jan 2027 — no active bidding windows |
| **Upcoming IPOs** | **6** | 1 `Confirmed Upcoming` (`Nexa Defence`) + 5 `Expected / Watchlist` (no DRHP filed) |
| **IPO Pipeline / DRHP** | **8** | 1 `DRHP Filed` (`Acko`) + 7 `SEBI Observations Received` (not guaranteed launches) |
| **Postponed / Withdrawn** | **8** | Expired/withdrawn/lapsed filings (incl. `Bajaj Energy` 2019 pre-2020 reference) |

---

## Year-by-Year Historical Status (`REAL` Listed IPOs Only)

| Year | Mainboard in Master | SME in Master | Official Exchange / SEBI Count | Reconciliation Status |
| --- | ---: | ---: | ---: | --- |
| 2020–2022 | 0 | 0 | Pending verification | Deferred (Phase 3 batch ingestion) |
| 2023 | 2 | 0 | Pending verification | Partial seed (`IREDA`, `Tata Technologies`) |
| 2024 | 45 | 0 | Pending verification | Partial seed (44 in `ipo_data.csv` + `Capital SFB`) |
| 2025–2026 | 0 | 0 | Pending verification | Deferred (Phase 3 batch ingestion) |
| 2027 Upcoming (confirmed) | 0 | 1 | Ongoing | `Nexa Defence (I) IPO` (opens `2027-01-07`) |

---

## Phase 2.5 Quality Notes
- All **22 new records** have **direct HTTPS source URLs** (`0` unresolved redirects), `gmp = NULL` (`Not Available`), `last_verified_date = 2027-01-02`, and searchable aliases.
- **5 records** carry explicit conflict/caveat flags (`Acko`, `boAt`, `Arohan`, `CarDekho`, `Hero FinCorp`).
- **1 record** (`Bajaj Energy IPO`) is single-source (`indmoney.com`) and flagged `PRE_2020_LAPSED_FILING`.
- **SEBI observations** are labelled `SEBI Observations Received` — never guaranteed approval.
