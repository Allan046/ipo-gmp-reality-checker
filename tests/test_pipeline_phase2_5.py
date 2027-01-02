"""Automated quality-control tests for Phase 2.5 upcoming & pipeline IPO records."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.calculations import load_data as load_legacy_data
from src.dashboard_utils import (
    compute_kpis,
    count_sections,
    enrich_master_for_display,
    filter_master_directory,
    master_to_gmp_analytics_df,
)
from src.schema import is_blank, load_master
from src.search import search_ipos

MASTER_CSV = ROOT / "data" / "ipo_master.csv"
LEGACY_CSV = ROOT / "data" / "ipo_data.csv"


class TestPhase25PipelineRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.now_ist = datetime(2027, 1, 2, 8, 30, tzinfo=timezone.utc)  # 2027-01-02 14:00 IST
        cls.master_df = load_master(MASTER_CSV, validate_rows=True)
        cls.enriched = enrich_master_for_display(cls.master_df, now_ist=cls.now_ist)
        cls.new_rows = cls.enriched[cls.enriched["legacy_source"] == "phase2_5_research"].copy()

    def test_22_new_records_added_with_null_gmp(self) -> None:
        self.assertEqual(len(self.new_rows), 22)
        for _, row in self.new_rows.iterrows():
            self.assertTrue(is_blank(row["gmp"]), msg=f"Expected NULL GMP for {row['ipo_name']}")
            self.assertEqual(row["gmp_status"], "UNAVAILABLE")
            self.assertEqual(row["last_verified_date"], "2027-01-02")

    def test_all_new_source_urls_are_direct_https(self) -> None:
        for _, row in self.new_rows.iterrows():
            url = str(row["source_url"]).strip()
            self.assertTrue(url.startswith("https://"), msg=f"Invalid URL for {row['ipo_name']}: {url}")
            self.assertNotIn("vertexaisearch.cloud.google.com", url, msg=f"Unresolved redirect for {row['ipo_name']}")

    def test_exact_section_counts_on_2027_01_02(self) -> None:
        counts = count_sections(self.enriched, now_ist=self.now_ist)
        self.assertEqual(counts["All IPOs (2020+)"], 69)  # 46 legacy + Capital SFB + Demo + 21 (excl. Bajaj Energy 2019)
        self.assertEqual(counts["Mainboard IPOs"], 68)    # 47 historical + 21 new Mainboard
        self.assertEqual(counts["SME IPOs"], 1)           # Nexa Defence (I)
        self.assertEqual(counts["Open IPOs"], 0)
        self.assertEqual(counts["Upcoming IPOs"], 6)      # 1 Confirmed Upcoming + 5 Expected / Watchlist
        self.assertEqual(counts["IPO Pipeline / DRHP"], 8)  # 1 DRHP Filed + 7 SEBI Observations Received
        self.assertEqual(counts["Historical IPOs"], 48)   # 46 legacy REAL + Capital SFB + Demo IPO
        self.assertEqual(counts["Postponed / Withdrawn"], 8)

    def test_bajaj_energy_excluded_from_2020_plus_counts(self) -> None:
        all_2020 = filter_master_directory(self.enriched, section="All IPOs (2020+)", now_ist=self.now_ist)
        hist = filter_master_directory(self.enriched, section="Historical IPOs", now_ist=self.now_ist)
        withdrawn = filter_master_directory(self.enriched, section="Postponed / Withdrawn", now_ist=self.now_ist)
        self.assertNotIn("Bajaj Energy IPO", all_2020["ipo_name"].tolist())
        self.assertNotIn("Bajaj Energy IPO", hist["ipo_name"].tolist())
        self.assertIn("Bajaj Energy IPO", withdrawn["ipo_name"].tolist())

    def test_all_new_records_searchable_and_aliases_work(self) -> None:
        for _, row in self.new_rows.iterrows():
            hits = search_ipos(self.enriched, row["ipo_name"])
            self.assertTrue(
                any(h["ipo_id"] == row["ipo_id"] for h in hits),
                msg=f"Could not find {row['ipo_name']} by name",
            )
        alias_checks = {
            "Acko": "Acko Technology & Services IPO",
            "Zepto": "Zepto IPO",
            "Razorpay": "Razorpay Software IPO",
            "Shriram Housing": "Truhome Finance IPO",
            "TruHome": "Truhome Finance IPO",
            "JC Brothers": "Marri Retail IPO",
            "Hero Fincorp": "Hero FinCorp IPO",
            "Allchem": "Allchem Lifescience IPO",
            "CarDekho": "CarDekho (Girnar Software) IPO",
            "Girnar": "CarDekho (Girnar Software) IPO",
            "Haldiram's": "Haldiram Snacks Food IPO",
            "Prestige": "Prestige Hospitality Ventures IPO",
            "VLCC": "VLCC Health Care IPO",
            "PharmEasy": "PharmEasy (API Holdings) IPO",
            "API Holdings": "PharmEasy (API Holdings) IPO",
            "Servify": "Servify (Service Lee) IPO",
            "HFE": "Hero Future Energies IPO",
            "Flipkart": "Flipkart IPO",
            "PhonePe": "PhonePe IPO",
            "Fabindia": "Fabindia IPO",
            "boAt": "boAt (Imagine Marketing) IPO",
            "Imagine Marketing": "boAt (Imagine Marketing) IPO",
            "Bajaj Energy": "Bajaj Energy IPO",
            "Arohan": "Arohan Financial Services IPO",
            "Droom": "Droom Technology IPO",
            "Nexa": "Nexa Defence (I) IPO",
        }
        for q, expected_name in alias_checks.items():
            hits = search_ipos(self.enriched, q)
            self.assertTrue(
                any(h["ipo_name"] == expected_name for h in hits),
                msg=f"Alias search '{q}' did not return '{expected_name}'",
            )

    def test_kpi_parity_unchanged_after_phase_2_5(self) -> None:
        real_master = self.enriched[self.enriched["data_status"] == "REAL"].copy()
        adapted = master_to_gmp_analytics_df(real_master)
        self.assertEqual(len(adapted), 46)
        legacy_real = load_legacy_data(LEGACY_CSV)
        legacy_real = legacy_real[legacy_real["data_status"] == "REAL"].copy()
        km = compute_kpis(adapted)
        kl = compute_kpis(legacy_real)
        for k in ("total_ipos", "avg_gmp", "avg_est_gain_pct", "avg_actual_gain_pct", "mae_pp", "rmse_pp", "bias_pp", "directional_hits"):
            self.assertAlmostEqual(float(km[k]), float(kl[k]), places=6, msg=f"KPI drift on {k}")

    def test_single_source_flagged_for_bajaj_energy(self) -> None:
        bajaj = self.new_rows[self.new_rows["ipo_name"] == "Bajaj Energy IPO"].iloc[0]
        self.assertTrue(bool(bajaj["single_source_flag"]))
        self.assertEqual(int(bajaj["source_count"]), 1)

    def test_conflicts_flagged(self) -> None:
        flagged = set(self.new_rows[self.new_rows["gmp_conflict_flag"] == "YES"]["ipo_name"].tolist())
        expected = {
            "Acko Technology & Services IPO",
            "boAt (Imagine Marketing) IPO",
            "Arohan Financial Services IPO",
            "CarDekho (Girnar Software) IPO",
            "Hero FinCorp IPO",
        }
        self.assertTrue(expected.issubset(flagged))


if __name__ == "__main__":
    unittest.main()
