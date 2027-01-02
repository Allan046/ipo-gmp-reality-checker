"""Automated tests for global search & unique-ID lookup in src/search.py."""

from __future__ import annotations

from pathlib import Path
import sys
import time
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.schema import MASTER_COLUMNS, load_master
from src.search import get_record_by_id, search_ipos

MASTER_CSV = ROOT / "data" / "ipo_master.csv"


class TestGlobalSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.master_df = load_master(MASTER_CSV, validate_rows=True)

    def test_case_insensitive_partial_match(self) -> None:
        hits = search_ipos(self.master_df, "swig")
        self.assertTrue(any(h["ipo_name"] == "Swiggy IPO" for h in hits))

    def test_variant_tolerance_limited_vs_ltd(self) -> None:
        hits = search_ipos(self.master_df, "Bajaj Housing Finance Limited")
        self.assertGreaterEqual(len(hits), 1)
        self.assertEqual(hits[0]["ipo_name"], "Bajaj Housing Finance IPO")

    def test_alias_matching(self) -> None:
        ixigo_hits = search_ipos(self.master_df, "ixigo")
        self.assertEqual(ixigo_hits[0]["ipo_name"], "Le Travenues Technology (ixigo) IPO")
        firstcry_hits = search_ipos(self.master_df, "FirstCry")
        self.assertEqual(firstcry_hits[0]["ipo_name"], "Brainbees Solutions (FirstCry) IPO")

    def test_no_match_returns_empty_list(self) -> None:
        self.assertEqual(search_ipos(self.master_df, "zzzznonexistentcompany123"), [])
        self.assertEqual(search_ipos(self.master_df, "   "), [])

    def test_get_record_by_unique_id(self) -> None:
        hits = search_ipos(self.master_df, "Capital Small Finance")
        self.assertEqual(len(hits), 1)
        rec = get_record_by_id(self.master_df, hits[0]["ipo_id"])
        self.assertIsNotNone(rec)
        assert rec is not None
        self.assertEqual(rec["ipo_name"], "Capital Small Finance Bank IPO")
        self.assertEqual(rec["gmp_status"], "UNAVAILABLE")
        self.assertIsNone(get_record_by_id(self.master_df, "NO-SUCH-ID"))

    def test_synthetic_visibility_and_exclusion(self) -> None:
        all_hits = search_ipos(self.master_df, "Demo IPO", include_synthetic=True)
        self.assertEqual(len(all_hits), 1)
        self.assertTrue(all_hits[0]["is_synthetic"])
        self.assertEqual(search_ipos(self.master_df, "Demo IPO", include_synthetic=False), [])

    def test_pipeline_date_not_announced_label(self) -> None:
        row = {col: "" for col in MASTER_COLUMNS}
        row.update(
            {
                "ipo_id": "IPO-PIPE-FUTURETECH-0001",
                "ipo_name": "FutureTech Systems IPO",
                "company_name": "FutureTech Systems Limited",
                "normalized_name": "futuretechsystems",
                "category": "SME",
                "status": "DRHP filed, awaiting SEBI observations",
                "data_status": "REAL",
                "is_synthetic": False,
                "issue_year": pd.NA,
                "listing_year": pd.NA,
            }
        )
        df = pd.concat([self.master_df, pd.DataFrame([row])], ignore_index=True)
        hits = search_ipos(df, "FutureTech")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["year_label"], "Date not announced")
        self.assertEqual(hits[0]["category"], "SME")

    def test_search_speed_on_2000_rows(self) -> None:
        big = pd.concat([self.master_df] * 42, ignore_index=True)
        t0 = time.perf_counter()
        hits = search_ipos(big, "Hyundai")
        elapsed_ms = (time.perf_counter() - t0) * 1000
        self.assertGreater(len(hits), 0)
        self.assertLess(elapsed_ms, 1000.0, f"Search took too long: {elapsed_ms:.1f} ms")


if __name__ == "__main__":
    unittest.main()
