"""Automated tests for Phase 1 schema, preservation, IST status, and calculations."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys
import unittest

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.calculations import load_data as load_legacy_data
from src.dashboard_utils import compute_kpis
from src.schema import (
    IST_TZ,
    MASTER_COLUMNS,
    check_legacy_46_integrity,
    compute_ist_status,
    find_potential_duplicates,
    generate_ipo_id,
    is_blank,
    load_master,
    normalize_company_name,
    normalize_exchanges,
    validate_master,
)

LEGACY_CSV = ROOT / "data" / "ipo_data.csv"
UNAVAIL_CSV = ROOT / "data" / "ipo_unavailable_gmp_audit.csv"
MASTER_CSV = ROOT / "data" / "ipo_master.csv"


class TestMasterSchemaAndPreservation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.master_df = load_master(MASTER_CSV, validate_rows=True)
        cls.legacy_df = load_legacy_data(LEGACY_CSV)

    def test_record_counts(self) -> None:
        self.assertEqual(len(self.master_df), 70)
        self.assertEqual(int((self.master_df["data_status"] == "REAL").sum()), 69)
        self.assertEqual(int((self.master_df["data_status"] == "SYNTHETIC").sum()), 1)
        self.assertEqual(int(self.master_df["legacy_46_ref"].sum()), 46)

    def test_schema_columns_exact(self) -> None:
        self.assertEqual(list(self.master_df.columns), MASTER_COLUMNS)

    def test_legacy_46_plus_demo_plus_capital_sfb_intact(self) -> None:
        result = check_legacy_46_integrity(self.master_df, LEGACY_CSV, UNAVAIL_CSV)
        self.assertTrue(result["ok"], msg=f"Integrity mismatches: {result['mismatches']}")
        self.assertEqual(result["legacy_real_matched"], 46)
        self.assertEqual(result["legacy_synth_matched"], 1)
        self.assertEqual(result["unavailable_matched"], 1)

    def test_synthetic_demo_clearly_flagged(self) -> None:
        demo = self.master_df[self.master_df["ipo_name"] == "Demo IPO"]
        self.assertEqual(len(demo), 1)
        row = demo.iloc[0]
        self.assertEqual(row["data_status"], "SYNTHETIC")
        self.assertTrue(bool(row["is_synthetic"]))
        self.assertEqual(row["category"], "DEMO")
        self.assertFalse(bool(row["legacy_46_ref"]))

    def test_capital_small_finance_bank_has_null_gmp(self) -> None:
        csfb = self.master_df[self.master_df["ipo_name"] == "Capital Small Finance Bank IPO"]
        self.assertEqual(len(csfb), 1)
        row = csfb.iloc[0]
        self.assertTrue(is_blank(row["gmp"]))
        self.assertEqual(row["gmp_status"], "UNAVAILABLE")
        self.assertEqual(row["data_status"], "REAL")
        self.assertFalse(bool(row["is_synthetic"]))
        self.assertTrue(is_blank(row["estimated_gain_pct"]))
        self.assertTrue(is_blank(row["error_pct_points"]))

    def test_unique_ids_and_no_duplicates(self) -> None:
        self.assertEqual(self.master_df["ipo_id"].nunique(), len(self.master_df))
        self.assertEqual(find_potential_duplicates(self.master_df), [])

    def test_no_pre_2020_records(self) -> None:
        dates = pd.to_datetime(self.master_df["listing_date"].replace("", pd.NA), errors="coerce").dropna()
        self.assertEqual(len(dates), 49)  # 48 listed + 1 confirmed upcoming (Nexa Defence 2027-01-14)
        self.assertTrue((dates >= pd.Timestamp("2020-01-01")).all())

    def test_calculations_parity_before_vs_after(self) -> None:
        legacy_real = self.legacy_df[self.legacy_df["data_status"] == "REAL"].copy()
        kpis = compute_kpis(legacy_real)
        self.assertEqual(kpis["total_ipos"], 46)
        self.assertAlmostEqual(kpis["avg_gmp"], 131.593478, places=4)
        self.assertAlmostEqual(kpis["avg_est_gain_pct"], 29.747434, places=4)
        self.assertAlmostEqual(kpis["avg_actual_gain_pct"], 30.365710, places=4)
        self.assertAlmostEqual(kpis["mae_pp"], 12.801665, places=4)
        self.assertAlmostEqual(kpis["rmse_pp"], 18.540193, places=4)
        self.assertAlmostEqual(kpis["bias_pp"], 0.618276, places=4)
        self.assertEqual(kpis["directional_hits"], 35)

        # Compare master derived fields vs src/calculations.py for all 46 REAL rows
        master_real = self.master_df[self.master_df["legacy_46_ref"] == True].set_index("ipo_name")
        for _, lr in legacy_real.iterrows():
            mr = master_real.loc[lr["ipo_name"]]
            self.assertAlmostEqual(float(mr["estimated_listing_price"]), float(lr["estimated_listing_price"]), places=3)
            self.assertAlmostEqual(float(mr["estimated_gain_pct"]), float(lr["estimated_gain_pct"]), places=3)
            self.assertAlmostEqual(float(mr["listing_gain_pct"]), float(lr["actual_gain_pct"]), places=3)
            self.assertAlmostEqual(float(mr["error_pct_points"]), float(lr["error_pct_points"]), places=3)

    def test_cleaned_audit_notes_preserve_legacy_notes(self) -> None:
        by_name = self.master_df.set_index("ipo_name")
        self.assertNotIn("NSE open price Rs 796.35.", by_name.loc["Akums Drugs and Pharmaceuticals IPO", "notes"])
        self.assertIn("796.35 -> 725.0", by_name.loc["Akums Drugs and Pharmaceuticals IPO", "notes"])
        self.assertIn("NSE open price Rs 796.35.", by_name.loc["Akums Drugs and Pharmaceuticals IPO", "legacy_notes"])
        self.assertNotIn("NSE open price Rs 75.", by_name.loc["Niva Bupa Health Insurance IPO", "notes"])
        self.assertNotIn("NSE open price Rs 437.00", by_name.loc["Suraksha Diagnostic IPO", "notes"])


class TestValidationRules(unittest.TestCase):
    def _base_row(self, **overrides: object) -> dict[str, object]:
        row = {col: "" for col in MASTER_COLUMNS}
        row.update(
            {
                "ipo_id": generate_ipo_id("Test Corp IPO", "Test Corp Ltd", "2026-05-01", "2026-05-08"),
                "ipo_name": "Test Corp IPO",
                "company_name": "Test Corp Ltd",
                "issue_type": "IPO",
                "category": "Mainboard",
                "exchanges": "NSE;BSE",
                "data_status": "REAL",
                "is_synthetic": False,
                "legacy_46_ref": False,
                "opening_date": "2026-05-01",
                "closing_date": "2026-05-04",
                "listing_date": "2026-05-08",
                "date_confidence": "confirmed",
                "status": "Listed",
                "source_count": 2,
                "gmp_status": "UNAVAILABLE",
                "gmp_is_unofficial": True,
                "gmp_date_precision": "UNAVAILABLE",
                "gmp_conflict_flag": "UNAVAILABLE",
            }
        )
        row.update(overrides)
        return row

    def test_duplicate_ltd_limited_same_date_rejected(self) -> None:
        r1 = self._base_row(ipo_id="ID-1", ipo_name="Alpha Tech IPO", company_name="Alpha Tech Ltd")
        r2 = self._base_row(ipo_id="ID-2", ipo_name="Alpha Tech Limited IPO", company_name="Alpha Tech Limited", exchanges="BSE")
        with self.assertRaises(ValueError) as ctx:
            validate_master(pd.DataFrame([r1, r2]))
        self.assertIn("duplicate IPO", str(ctx.exception))

    def test_same_company_different_issue_date_allowed(self) -> None:
        r1 = self._base_row(ipo_id="ID-1", opening_date="2021-01-10", closing_date="2021-01-12", listing_date="2021-01-18")
        r2 = self._base_row(ipo_id="ID-2", opening_date="2025-03-10", closing_date="2025-03-12", listing_date="2025-03-18")
        df = validate_master(pd.DataFrame([r1, r2]))
        self.assertEqual(len(df), 2)

    def test_pre_2020_historical_rejected(self) -> None:
        r = self._base_row(opening_date="2019-12-15", closing_date="2019-12-17", listing_date="2019-12-23")
        with self.assertRaises(ValueError) as ctx:
            validate_master(pd.DataFrame([r]))
        self.assertIn("before 2020-01-01", str(ctx.exception))

    def test_active_drhp_pipeline_with_old_filing_date_allowed(self) -> None:
        r = self._base_row(
            opening_date="",
            closing_date="",
            listing_date="",
            drhp_filing_date="2025-11-20",
            date_confidence="unknown",
            status="DRHP filed, awaiting SEBI observations",
        )
        df = validate_master(pd.DataFrame([r]))
        self.assertEqual(len(df), 1)
        self.assertTrue(pd.isna(df.iloc[0]["issue_year"]))

    def test_non_ipo_excluded_by_default(self) -> None:
        for bad_type in ("FPO", "RIGHTS", "REIT", "INVIT"):
            r = self._base_row(issue_type=bad_type)
            with self.assertRaises(ValueError):
                validate_master(pd.DataFrame([r]))

    def test_infinite_numeric_rejected(self) -> None:
        r = self._base_row(issue_price="inf")
        with self.assertRaises(ValueError):
            validate_master(pd.DataFrame([r]))

    def test_normalize_helpers(self) -> None:
        self.assertEqual(
            normalize_company_name("Example & Sons India Private Limited"),
            normalize_company_name("Example and Sons Pvt. Ltd. IPO"),
        )
        self.assertEqual(normalize_exchanges("NSE Emerge / bse"), "BSE;NSE")

    def test_gmp_available_without_value_rejected(self) -> None:
        r = self._base_row(gmp="", gmp_status="AVAILABLE")
        with self.assertRaises(ValueError):
            validate_master(pd.DataFrame([r]))

    def test_gmp_always_marked_unofficial(self) -> None:
        r = self._base_row(issue_price=100, gmp=15, gmp_status="AVAILABLE", gmp_is_unofficial=False)
        df = validate_master(pd.DataFrame([r]))
        self.assertTrue(bool(df.iloc[0]["gmp_is_unofficial"]))


class TestISTStatusLogic(unittest.TestCase):
    def test_date_transitions_in_ist(self) -> None:
        # 2027-01-02 23:30 UTC == 2027-01-03 05:00 IST (date flip!)
        now_utc = datetime(2027, 1, 2, 23, 30, tzinfo=datetime.now().astimezone().tzinfo)
        now_ist = now_utc.astimezone(IST_TZ)
        # Use explicit UTC timestamp to avoid host TZ dependency
        from datetime import timezone
        late_utc = datetime(2027, 1, 2, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(
            compute_ist_status("2027-01-03", "2027-01-05", "2027-01-08", now_ist=late_utc),
            "Open",
        )
        self.assertEqual(
            compute_ist_status("2027-01-04", "2027-01-06", "2027-01-10", now_ist=late_utc),
            "Upcoming",
        )
        self.assertEqual(
            compute_ist_status("2026-12-28", "2026-12-30", "2027-01-05", now_ist=late_utc),
            "Closed awaiting listing",
        )
        self.assertEqual(
            compute_ist_status("2026-12-28", "2026-12-30", "2027-01-03", now_ist=late_utc),
            "Listed",
        )
        self.assertEqual(
            compute_ist_status("", "", "", current_status="DRHP filed, awaiting SEBI observations", now_ist=now_ist),
            "DRHP filed, awaiting SEBI observations",
        )
        self.assertEqual(
            compute_ist_status("2026-05-01", "2026-05-03", "", current_status="Withdrawn", now_ist=late_utc),
            "Withdrawn",
        )


if __name__ == "__main__":
    unittest.main()
