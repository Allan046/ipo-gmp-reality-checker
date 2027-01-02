"""Automated unit and Streamlit AppTest tests for Phase 2 dashboard & mobile search."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.calculations import load_data as load_legacy_data
from src.dashboard_utils import (
    DASHBOARD_SECTIONS,
    DATE_NOT_ANNOUNCED,
    GMP_NOT_AVAILABLE,
    build_directory_table,
    compute_kpis,
    count_sections,
    enrich_master_for_display,
    filter_master_directory,
    format_gmp_display,
    format_year_label,
    get_exchange_options,
    get_year_options,
    master_to_gmp_analytics_df,
)
from src.schema import MASTER_COLUMNS, load_master

MASTER_CSV = ROOT / "data" / "ipo_master.csv"
LEGACY_CSV = ROOT / "data" / "ipo_data.csv"
APP_PY = ROOT / "app.py"


class TestDashboardUtilsPhase2(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.master_df = load_master(MASTER_CSV, validate_rows=True)
        cls.legacy_df = load_legacy_data(LEGACY_CSV)
        cls.enriched = enrich_master_for_display(cls.master_df)

    def test_format_gmp_display_rules(self) -> None:
        self.assertEqual(format_gmp_display(None, "UNAVAILABLE"), GMP_NOT_AVAILABLE)
        self.assertEqual(format_gmp_display("", "UNAVAILABLE"), GMP_NOT_AVAILABLE)
        self.assertEqual(format_gmp_display(float("nan"), "AVAILABLE"), GMP_NOT_AVAILABLE)
        self.assertEqual(format_gmp_display(float("inf"), "AVAILABLE"), GMP_NOT_AVAILABLE)
        self.assertEqual(format_gmp_display(20.0, "SYNTHETIC", is_synthetic=True), "₹20.00 [DEMO]")
        self.assertEqual(format_gmp_display(72.0, "AVAILABLE", is_synthetic=False), "₹72.00 (unofficial)")

    def test_format_year_label(self) -> None:
        self.assertEqual(format_year_label(2024, 2024), "2024")
        self.assertEqual(format_year_label(None, 2023), "2023")
        self.assertEqual(format_year_label(pd.NA, pd.NA), DATE_NOT_ANNOUNCED)
        self.assertEqual(format_year_label("", ""), DATE_NOT_ANNOUNCED)

    def test_gmp_analytics_adapter_preserves_46_real_parity(self) -> None:
        real_master = self.enriched[self.enriched["data_status"] == "REAL"].copy()
        adapted = master_to_gmp_analytics_df(real_master)
        # Capital Small Finance Bank has NULL GMP so excluded from GMP error math (47 -> 46)
        self.assertEqual(len(adapted), 46)
        self.assertNotIn("Capital Small Finance Bank IPO", adapted["ipo_name"].tolist())

        legacy_real = self.legacy_df[self.legacy_df["data_status"] == "REAL"].copy()
        k_master = compute_kpis(adapted)
        k_legacy = compute_kpis(legacy_real)
        for key in (
            "total_ipos",
            "real_count",
            "synthetic_count",
            "avg_gmp",
            "avg_est_gain_pct",
            "avg_actual_gain_pct",
            "mae_pp",
            "rmse_pp",
            "bias_pp",
            "directional_hits",
            "directional_accuracy_pct",
        ):
            self.assertAlmostEqual(float(k_master[key]), float(k_legacy[key]), places=6, msg=f"KPI drift: {key}")

    def test_directory_table_keeps_null_gmp_and_synthetic(self) -> None:
        tbl = build_directory_table(self.enriched)
        self.assertEqual(len(tbl), 70)
        csfb = tbl[tbl["IPO Name"] == "Capital Small Finance Bank IPO"].iloc[0]
        self.assertEqual(csfb["GMP (Unofficial)"], GMP_NOT_AVAILABLE)
        demo = tbl[tbl["IPO Name"] == "Demo IPO"].iloc[0]
        self.assertIn("[DEMO]", demo["Status"])
        self.assertEqual(demo["Data Status"], "SYNTHETIC")

    def test_sections_and_filters_with_pipeline_records(self) -> None:
        extra_rows = []
        base = {c: "" for c in MASTER_COLUMNS}
        extra_rows.append(
            {
                **base,
                "ipo_id": "IPO-2027-OPEN-TEST",
                "ipo_name": "Open Test SME IPO",
                "company_name": "Open Test SME Ltd",
                "normalized_name": "opentestsme",
                "issue_type": "IPO",
                "category": "SME",
                "exchanges": "NSE",
                "data_status": "REAL",
                "is_synthetic": False,
                "legacy_46_ref": False,
                "opening_date": "2027-01-01",
                "closing_date": "2027-01-05",
                "listing_date": "",
                "date_confidence": "confirmed",
                "status": "Upcoming",
                "issue_year": 2027,
                "listing_year": pd.NA,
                "gmp_status": "UNAVAILABLE",
                "gmp_is_unofficial": True,
                "gmp_date_precision": "UNAVAILABLE",
                "gmp_conflict_flag": "UNAVAILABLE",
                "source_count": 1,
                "single_source_flag": True,
            }
        )
        extra_rows.append(
            {
                **base,
                "ipo_id": "IPO-2027-UPCOMING-TEST",
                "ipo_name": "Upcoming Test IPO",
                "company_name": "Upcoming Test Ltd",
                "normalized_name": "upcomingtest",
                "issue_type": "IPO",
                "category": "Mainboard",
                "exchanges": "BSE;NSE",
                "data_status": "REAL",
                "is_synthetic": False,
                "legacy_46_ref": False,
                "opening_date": "2027-02-10",
                "closing_date": "2027-02-12",
                "listing_date": "",
                "date_confidence": "expected",
                "status": "Upcoming",
                "issue_year": 2027,
                "listing_year": pd.NA,
                "gmp_status": "UNAVAILABLE",
                "gmp_is_unofficial": True,
                "gmp_date_precision": "UNAVAILABLE",
                "gmp_conflict_flag": "UNAVAILABLE",
                "source_count": 1,
                "single_source_flag": True,
            }
        )
        extra_rows.append(
            {
                **base,
                "ipo_id": "IPO-PIPE-DRHP-TEST",
                "ipo_name": "Pipeline DRHP IPO",
                "company_name": "Pipeline DRHP Ltd",
                "normalized_name": "pipelinedrhp",
                "issue_type": "IPO",
                "category": "SME",
                "exchanges": "BSE",
                "data_status": "REAL",
                "is_synthetic": False,
                "legacy_46_ref": False,
                "opening_date": "",
                "closing_date": "",
                "listing_date": "",
                "drhp_filing_date": "2026-10-12",
                "date_confidence": "unknown",
                "status": "DRHP filed, awaiting SEBI observations",
                "issue_year": pd.NA,
                "listing_year": pd.NA,
                "gmp_status": "UNAVAILABLE",
                "gmp_is_unofficial": True,
                "gmp_date_precision": "UNAVAILABLE",
                "gmp_conflict_flag": "UNAVAILABLE",
                "source_count": 1,
                "single_source_flag": True,
            }
        )

        # 2027-01-02 10:00 IST
        now_ist = datetime(2027, 1, 2, 4, 30, tzinfo=timezone.utc)
        combo = enrich_master_for_display(
            pd.concat([self.master_df, pd.DataFrame(extra_rows)], ignore_index=True),
            now_ist=now_ist,
        )
        counts = count_sections(combo, now_ist=now_ist)
        # Base 70 rows (69 in All IPOs 2020+ excluding pre-2020 Bajaj Energy) + 3 temp rows
        self.assertEqual(counts["All IPOs (2020+)"], 72)
        self.assertEqual(counts["Mainboard IPOs"], 69)
        self.assertEqual(counts["SME IPOs"], 3)
        self.assertEqual(counts["Open IPOs"], 1)
        self.assertEqual(counts["Upcoming IPOs"], 7)
        self.assertEqual(counts["IPO Pipeline / DRHP"], 9)

        years = get_year_options(combo)
        self.assertIn(DATE_NOT_ANNOUNCED, years)
        self.assertEqual(years[0], "2027")
        self.assertEqual(get_exchange_options(combo), ["BSE", "NSE"])

        undated = filter_master_directory(combo, years=[DATE_NOT_ANNOUNCED], now_ist=now_ist)
        self.assertIn("Pipeline DRHP IPO", undated["ipo_name"].tolist())
        self.assertEqual(len(undated), 21)  # 20 undated 2020+ Phase 2.5 rows + temp row

        bse_sme = filter_master_directory(combo, categories=["SME"], exchanges=["BSE"], now_ist=now_ist)
        self.assertEqual(bse_sme["ipo_name"].tolist(), ["Pipeline DRHP IPO"])

        real_only = filter_master_directory(combo, scope="REAL IPOs Only", now_ist=now_ist)
        self.assertFalse((real_only["data_status"] == "SYNTHETIC").any())

    def test_append_master_ipo_writes_only_to_target_csv(self) -> None:
        from datetime import date
        import app as app_mod

        with tempfile.TemporaryDirectory() as tmp:
            tmp_master = Path(tmp) / "ipo_master.csv"
            shutil.copy2(MASTER_CSV, tmp_master)
            legacy_before = LEGACY_CSV.read_bytes()

            saved = app_mod.append_master_ipo_record(
                tmp_master,
                ipo_name="Temp Test Upcoming IPO",
                company_name="Temp Test Upcoming Ltd",
                category="SME",
                exchanges=["NSE"],
                status="Upcoming",
                date_confidence="expected",
                opening_date=date(2027, 3, 1),
                closing_date=date(2027, 3, 4),
                listing_date=None,
                issue_price=None,
                listing_price=None,
                subscription_times=None,
                gmp_available=False,
                gmp=None,
                gmp_date=None,
                gmp_source="",
                data_status="REAL",
                source_url="https://www.sebi.gov.in/",
                notes="Temp unit test row",
            )
            self.assertEqual(saved["gmp_text"], GMP_NOT_AVAILABLE)
            after_df = load_master(tmp_master, validate_rows=True)
            self.assertEqual(len(after_df), 71)
            self.assertEqual(LEGACY_CSV.read_bytes(), legacy_before)


class TestStreamlitAppUI(unittest.TestCase):
    def _run_app(self) -> AppTest:
        at = AppTest.from_file(str(APP_PY), default_timeout=20)
        at.run()
        return at

    def test_default_load_and_scope(self) -> None:
        at = self._run_app()
        self.assertEqual(len(at.exception), 0, msg=f"App exceptions: {at.exception}")
        self.assertEqual(len(at.error), 0, msg=f"App errors: {at.error}")
        # Default scope must be All (REAL + SYNTHETIC)
        scope_radio = at.radio(key="filter_scope")
        self.assertEqual(scope_radio.value, "All (REAL + SYNTHETIC)")
        # Global search lives in main area (not sidebar)
        main_search = [ti for ti in at.text_input if ti.key == "global_ipo_search"]
        self.assertEqual(len(main_search), 1)
        sidebar_search = [ti for ti in at.sidebar.text_input if ti.key == "global_ipo_search"]
        self.assertEqual(len(sidebar_search), 0)
        # Directory table shows all 69 2020+ rows (Bajaj Energy 2019 excluded from 2020+)
        self.assertEqual(len(at.dataframe[0].value), 69)
        # Synthetic banner present
        banner_present = any("SYNTHETIC demo record(s)" in m.value for m in at.markdown)
        self.assertTrue(banner_present)

    def test_global_search_variants_aliases_id_and_no_match(self) -> None:
        at = self._run_app()
        # Switch scope to REAL IPOs Only — global search must STILL find Demo IPO!
        at.radio(key="filter_scope").set_value("REAL IPOs Only")
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(at.dataframe[0].value), 68)

        # Search Demo IPO even while REAL-only filter is active
        at.text_input(key="global_ipo_search").set_value("Demo IPO")
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertTrue(any("Demo IPO" in m.value and "SYNTHETIC DEMO" in m.value for m in at.markdown))

        # Search alias: ixigo
        at.text_input(key="global_ipo_search").set_value("ixigo")
        at.run()
        self.assertTrue(any("Le Travenues Technology (ixigo) IPO" in m.value for m in at.markdown))

        # Search Ltd/Limited variant
        at.text_input(key="global_ipo_search").set_value("Bajaj Housing Finance Limited")
        at.run()
        self.assertTrue(any("Bajaj Housing Finance IPO" in m.value for m in at.markdown))

        # Search unavailable GMP record
        at.text_input(key="global_ipo_search").set_value("Capital Small Finance")
        at.run()
        self.assertTrue(any("Capital Small Finance Bank IPO" in m.value and "Not Available" in m.value for m in at.markdown))

        # Search exact IPO ID
        master_df = load_master(MASTER_CSV, validate_rows=True)
        swiggy_id = master_df[master_df["ipo_name"] == "Swiggy IPO"].iloc[0]["ipo_id"]
        at.text_input(key="global_ipo_search").set_value(swiggy_id)
        at.run()
        self.assertTrue(any("Swiggy IPO" in m.value for m in at.markdown))

        # Search nonexistent record
        at.text_input(key="global_ipo_search").set_value("zzzznonexistentipo999")
        at.run()
        self.assertTrue(any("No IPO records match" in i.value for i in at.info))

    def test_search_result_view_details_and_clear(self) -> None:
        at = self._run_app()
        at.text_input(key="global_ipo_search").set_value("FirstCry")
        at.run()
        open_btns = [b for b in at.button if b.key and b.key.startswith("search_open_")]
        self.assertEqual(len(open_btns), 1)
        open_btns[0].click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertIsNotNone(at.session_state["selected_ipo_id"])

        at.button(key="btn_clear_global_search").click()
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state["global_ipo_search"], "")

    def test_all_sections_render_without_error(self) -> None:
        at = self._run_app()
        for sec in DASHBOARD_SECTIONS:
            at.segmented_control(key="filter_section").set_value(sec)
            at.run()
            self.assertEqual(len(at.exception), 0, msg=f"Error in section '{sec}': {at.exception}")


if __name__ == "__main__":
    unittest.main()
