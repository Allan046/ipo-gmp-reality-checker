"""IPO GMP Reality Checker — Interactive FinTech Analytics & IPO Directory.

Wired to ``data/ipo_master.csv`` via ``src/schema.py`` and global mobile-first
search via ``src/search.py``, while preserving all existing GMP reality-check
calculations from ``src/calculations.py`` and keeping ``data/ipo_data.csv``
strictly read-only.
"""

from __future__ import annotations

from datetime import date
import html
import inspect
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pandas as pd
import streamlit as st

from src.dashboard_utils import (
    DASHBOARD_SECTIONS,
    DATE_NOT_ANNOUNCED,
    GMP_NOT_AVAILABLE,
    build_comparison_table,
    build_directory_table,
    build_error_chart,
    build_gain_comparison_chart,
    build_price_comparison_chart,
    build_subscription_scatter,
    compute_kpis,
    count_sections,
    enrich_for_display,
    enrich_master_for_display,
    filter_master_directory,
    format_gmp_display,
    format_year_label,
    get_exchange_options,
    get_year_options,
    master_to_gmp_analytics_df,
)
from src.schema import (
    MASTER_COLUMNS,
    VALID_DATE_CONFIDENCE,
    VALID_STATUSES,
    check_legacy_46_integrity,
    extract_aliases,
    generate_ipo_id,
    is_blank,
    load_master,
    normalize_company_name,
    normalize_exchanges,
    now_in_ist,
    save_master,
    validate_master,
)
from src.search import get_record_by_id, search_ipos

BASE_DIR = Path(__file__).parent
MASTER_DATA_PATH = BASE_DIR / "data" / "ipo_master.csv"
LEGACY_DATA_PATH = BASE_DIR / "data" / "ipo_data.csv"
UNAVAILABLE_AUDIT_PATH = BASE_DIR / "data" / "ipo_unavailable_gmp_audit.csv"

SCOPE_OPTIONS = [
    "All (REAL + SYNTHETIC)",
    "REAL IPOs Only",
    "SYNTHETIC Demo Only",
]


def _supports_param(func: Any, param: str) -> bool:
    """Feature-detect Streamlit kwargs for deployment compatibility (1.40+)."""
    try:
        return param in inspect.signature(func).parameters
    except (TypeError, ValueError):
        return False


_HAS_TEXT_TYPE_SEARCH = _supports_param(st.text_input, "type")
_HAS_TEXT_LIVE = _supports_param(st.text_input, "live")
_HAS_TEXT_AUTOCOMPLETE = _supports_param(st.text_input, "autocomplete")
_HAS_DIALOG = hasattr(st, "dialog")
_HAS_DIALOG_POSITION = _HAS_DIALOG and _supports_param(st.dialog, "position")
_HAS_SEGMENTED = hasattr(st, "segmented_control")
_HAS_CHART_ALT = _supports_param(st.plotly_chart, "alt")
_HAS_DF_ALT = _supports_param(st.dataframe, "alt")
_HAS_WIDTH_KW = _supports_param(st.dataframe, "width")
_HAS_BTN_WIDTH_KW = _supports_param(st.button, "width")
_HAS_ALERT_TITLE = _supports_param(st.info, "title")

st.set_page_config(
    page_title="IPO GMP Reality Checker | Indian IPO Directory & Analytics",
    page_icon=":material/monitoring:",
    layout="wide",
    initial_sidebar_state="auto",
)

CUSTOM_CSS = """
<style>
    /* Global canvas & typography */
    .stApp {
        background: radial-gradient(circle at 12% 0%, #13233E 0%, #0B1220 52%, #080E1A 100%);
        color: #E8EEF7;
        font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    }

    section[data-testid="stSidebar"] {
        background-color: #0D1729;
        border-right: 1px solid #1E3250;
    }

    .main .block-container {
        padding-top: 1.25rem;
        padding-bottom: 2.5rem;
        max-width: 1440px;
    }

    header[data-testid="stHeader"] {
        background: rgba(11, 18, 32, 0.82);
    }
    footer { visibility: hidden; }

    /* Hero header */
    .hero-card {
        background: linear-gradient(135deg, rgba(20, 36, 62, 0.96) 0%, rgba(13, 24, 44, 0.96) 100%);
        border: 1px solid #243B5C;
        border-radius: 14px;
        padding: 1.35rem 1.65rem;
        margin-bottom: 1.1rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        flex-wrap: wrap;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
    }
    .hero-eyebrow {
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        color: #38BDF8;
        margin-bottom: 0.3rem;
    }
    .hero-title {
        font-size: 1.85rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        color: #F8FAFC;
        margin: 0;
        line-height: 1.2;
    }
    .hero-subtitle {
        font-size: 0.92rem;
        color: #94A3B8;
        margin: 0.35rem 0 0 0;
        max-width: 720px;
    }
    .hero-badges {
        display: flex;
        gap: 0.5rem;
        flex-wrap: wrap;
        align-items: center;
    }

    /* Status pill badges (always paired with explicit text, never color-only) */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        padding: 0.30rem 0.70rem;
        border-radius: 999px;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        text-transform: uppercase;
        font-variant-numeric: tabular-nums;
    }
    .pill-real {
        background: rgba(16, 185, 129, 0.14);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.38);
    }
    .pill-synth {
        background: rgba(245, 158, 11, 0.14);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.40);
    }
    .pill-info {
        background: rgba(56, 189, 248, 0.12);
        color: #7DD3FC;
        border: 1px solid rgba(56, 189, 248, 0.35);
    }
    .pill-muted {
        background: rgba(148, 163, 184, 0.14);
        color: #CBD5E1;
        border: 1px solid rgba(148, 163, 184, 0.32);
    }
    .pill-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        display: inline-block;
    }
    .pill-real .pill-dot { background: #10B981; }
    .pill-synth .pill-dot { background: #F59E0B; }

    /* Search result card */
    .search-result-meta {
        font-size: 0.84rem;
        color: #CBD5E1;
        line-height: 1.45;
        margin-top: 0.15rem;
    }
    .search-result-title {
        font-size: 0.98rem;
        font-weight: 700;
        color: #F8FAFC;
        margin: 0 0 0.25rem 0;
        word-break: break-word;
    }
    .search-badge-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.35rem;
        margin: 0.3rem 0 0.35rem 0;
    }

    /* Warning banner when synthetic data is active */
    .synth-banner {
        background: rgba(245, 158, 11, 0.10);
        border: 1px solid rgba(245, 158, 11, 0.42);
        border-left: 4px solid #F59E0B;
        border-radius: 10px;
        padding: 0.75rem 1rem;
        margin: 0.65rem 0 1.05rem 0;
        font-size: 0.88rem;
        color: #FDE68A;
        line-height: 1.45;
    }
    .synth-banner strong { color: #FBBF24; }

    /* KPI card grid */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 0.9rem;
        margin-bottom: 1.05rem;
    }
    .kpi-card {
        background: linear-gradient(180deg, #13223B 0%, #0F1C31 100%);
        border: 1px solid #223858;
        border-radius: 12px;
        padding: 1.1rem 1.2rem;
        position: relative;
        overflow: hidden;
    }
    .kpi-accent {
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
    }
    .kpi-label {
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #94A3B8;
        margin-bottom: 0.4rem;
    }
    .kpi-value {
        font-size: 1.85rem;
        font-weight: 800;
        color: #F8FAFC;
        letter-spacing: -0.02em;
        line-height: 1.12;
        font-variant-numeric: tabular-nums;
    }
    .kpi-sub {
        font-size: 0.80rem;
        color: #94A3B8;
        margin-top: 0.45rem;
        line-height: 1.35;
        font-variant-numeric: tabular-nums;
    }
    .kpi-pos { color: #34D399; font-weight: 600; }
    .kpi-neg { color: #FB7185; font-weight: 600; }
    .kpi-cyan { color: #38BDF8; font-weight: 600; }
    .kpi-amber { color: #FBBF24; font-weight: 600; }

    /* Executive insight strip */
    .insight-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 0.85rem;
        margin-bottom: 1.2rem;
    }
    .insight-card {
        background: rgba(16, 28, 50, 0.78);
        border: 1px solid #1E3250;
        border-radius: 10px;
        padding: 0.85rem 1.05rem;
    }
    .insight-kicker {
        font-size: 0.70rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #94A3B8;
        margin-bottom: 0.25rem;
    }
    .insight-text {
        font-size: 0.88rem;
        color: #E2E8F0;
        line-height: 1.4;
        font-variant-numeric: tabular-nums;
    }

    /* Section headers */
    .section-title {
        font-size: 1.12rem;
        font-weight: 700;
        color: #F1F5F9;
        margin: 1.2rem 0 0.2rem 0;
    }
    .section-subtitle {
        font-size: 0.84rem;
        color: #94A3B8;
        margin: 0 0 0.75rem 0;
    }

    /* Methodology cards */
    .method-card {
        background: #101C32;
        border: 1px solid #223858;
        border-radius: 12px;
        padding: 1.1rem 1.2rem;
        height: 100%;
    }
    .method-card h4 {
        font-size: 0.94rem;
        font-weight: 700;
        color: #38BDF8;
        margin: 0 0 0.65rem 0;
    }
    .formula-box {
        background: #0A1324;
        border: 1px solid #1D314F;
        border-left: 3px solid #38BDF8;
        border-radius: 8px;
        padding: 0.55rem 0.8rem;
        margin-bottom: 0.55rem;
        font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
        font-size: 0.80rem;
        color: #E2E8F0;
        line-height: 1.45;
        overflow-x: auto;
    }
    .formula-box span.fname { color: #38BDF8; font-weight: 600; }
    .method-note {
        font-size: 0.83rem;
        color: #CBD5E1;
        line-height: 1.5;
        margin: 0.45rem 0 0 0;
    }

    /* Detail grid */
    .detail-kv-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.65rem;
        margin: 0.6rem 0;
    }
    .detail-kv {
        background: #101C32;
        border: 1px solid #223858;
        border-radius: 8px;
        padding: 0.55rem 0.75rem;
    }
    .detail-k {
        font-size: 0.70rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #94A3B8;
        font-weight: 700;
    }
    .detail-v {
        font-size: 0.90rem;
        color: #F8FAFC;
        font-weight: 600;
        margin-top: 0.15rem;
        word-break: break-word;
    }

    /* Sidebar metadata box */
    .sidebar-box {
        background: #111E36;
        border: 1px solid #213756;
        border-radius: 10px;
        padding: 0.85rem 0.95rem;
        margin-top: 0.75rem;
        font-size: 0.80rem;
        color: #CBD5E1;
        line-height: 1.5;
    }
    .sidebar-box strong { color: #F8FAFC; }

    /* Footer disclaimer */
    .app-footer {
        margin-top: 2rem;
        padding-top: 1rem;
        border-top: 1px solid #1E3250;
        font-size: 0.78rem;
        color: #94A3B8;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    /* Responsive breakpoints + mobile keyboard/touch safeguards */
    @media (max-width: 1100px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .insight-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 640px) {
        .main .block-container { padding-left: 0.85rem; padding-right: 0.85rem; }
        .kpi-grid { grid-template-columns: 1fr; }
        .detail-kv-grid { grid-template-columns: 1fr; }
        .hero-title { font-size: 1.40rem; }
        .hero-card { padding: 1.05rem 1.1rem; }
        /* Prevent Android/iOS browser auto-zoom on input focus & ensure comfortable tap targets */
        div[data-testid="stTextInput"] input {
            font-size: 16px !important;
            min-height: 44px !important;
        }
        div[data-testid="stButton"] button {
            min-height: 44px !important;
        }
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _df_kwargs(alt_text: str) -> dict[str, Any]:
    kw: dict[str, Any] = {"hide_index": True}
    if _HAS_WIDTH_KW:
        kw["width"] = "stretch"
    else:
        kw["use_container_width"] = True
    if _HAS_DF_ALT:
        kw["alt"] = alt_text
    return kw


def _chart_kwargs(alt_text: str) -> dict[str, Any]:
    kw: dict[str, Any] = {"config": {"displayModeBar": False}}
    if _HAS_WIDTH_KW:
        kw["width"] = "stretch"
    else:
        kw["use_container_width"] = True
    if _HAS_CHART_ALT:
        kw["alt"] = alt_text
    return kw


def _btn_width_kw() -> dict[str, Any]:
    return {"width": "stretch"} if _HAS_BTN_WIDTH_KW else {"use_container_width": True}


def _alert_info(body: str, title: str | None = None) -> None:
    if _HAS_ALERT_TITLE and title:
        st.info(body, title=title)
    elif title:
        st.info(f"**{title}**\n\n{body}")
    else:
        st.info(body)


def _alert_success(body: str, title: str | None = None) -> None:
    if _HAS_ALERT_TITLE and title:
        st.success(body, title=title, icon=":material/check_circle:")
    elif title:
        st.success(f"**{title}** — {body}")
    else:
        st.success(body)


def _alert_error(body: str, title: str | None = None) -> None:
    if _HAS_ALERT_TITLE and title:
        st.error(body, title=title)
    elif title:
        st.error(f"**{title}**\n\n{body}")
    else:
        st.error(body)


@st.cache_data(show_spinner=False)
def get_master_dataset(path_str: str, mtime: float) -> pd.DataFrame:
    """Load & validate ``data/ipo_master.csv`` via ``src.schema.load_master``."""
    _ = mtime
    return load_master(Path(path_str), validate_rows=True)


@st.cache_data(show_spinner=False)
def get_legacy_integrity_summary(
    master_path_str: str,
    master_mtime: float,
    legacy_path_str: str,
    unavail_path_str: str,
) -> dict[str, Any]:
    """Read-only check confirming the 46 legacy REAL records remain intact."""
    _ = master_mtime
    if not Path(legacy_path_str).exists():
        return {"ok": False, "mismatches": ["Legacy CSV missing"], "legacy_real_matched": 0, "legacy_real_expected": 46}
    master_df = load_master(Path(master_path_str), validate_rows=True)
    return check_legacy_46_integrity(
        master_df,
        Path(legacy_path_str),
        Path(unavail_path_str) if Path(unavail_path_str).exists() else None,
    )


def _fmt_num(value: Any, prefix: str = "", suffix: str = "", decimals: int = 2) -> str:
    if is_blank(value):
        return "Not Available"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "Not Available"
    if pd.isna(num):
        return "Not Available"
    if decimals == 0:
        return f"{prefix}{int(round(num)):,}{suffix}"
    return f"{prefix}{num:,.{decimals}f}{suffix}"


def _fmt_date(value: Any) -> str:
    return DATE_NOT_ANNOUNCED if is_blank(value) else str(value).strip()


def _render_record_detail_content(record: dict[str, Any]) -> None:
    """Render structured full details for a single IPO record (drawer or inline)."""
    is_synth = bool(record.get("is_synthetic", False)) or str(record.get("data_status", "")) == "SYNTHETIC"
    eff_status = str(record.get("effective_status") or record.get("status") or "Unknown")
    year_lbl = format_year_label(record.get("issue_year"), record.get("listing_year"))
    category = str(record.get("category") or "UNKNOWN")
    exchanges = str(record.get("exchanges") or "").replace(";", " / ") or "Not specified"
    gmp_text = format_gmp_display(record.get("gmp"), record.get("gmp_status"), is_synthetic=is_synth)

    if is_synth:
        st.warning(
            "This is a fictional practice record kept strictly for REAL vs SYNTHETIC separation testing.",
            title="SYNTHETIC DEMO RECORD",
        )

    st.markdown(f"### {record.get('ipo_name', 'Unknown IPO')}")
    st.caption(f"{record.get('company_name', '')} · ID: `{record.get('ipo_id', '')}`")

    badge_cls = "pill-synth" if is_synth else "pill-real"
    data_lbl = "SYNTHETIC DEMO" if is_synth else "REAL"
    st.markdown(
        f"""
        <div class="search-badge-row">
            <span class="pill {badge_cls}"><span class="pill-dot"></span>{html.escape(data_lbl)}</span>
            <span class="pill pill-info">{html.escape(category)}</span>
            <span class="pill pill-muted">{html.escape(year_lbl)}</span>
            <span class="pill pill-muted">{html.escape(eff_status)}</span>
            <span class="pill pill-muted">{html.escape(exchanges)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    kv_pairs = [
        ("Opening Date", _fmt_date(record.get("opening_date"))),
        ("Closing Date", _fmt_date(record.get("closing_date"))),
        ("Listing Date", _fmt_date(record.get("listing_date"))),
        ("Date Confidence", str(record.get("date_confidence") or "unknown").title()),
        ("Price Band (₹)", (
            f"₹{float(record['price_band_low']):,.2f} – ₹{float(record['price_band_high']):,.2f}"
            if not is_blank(record.get("price_band_low")) and not is_blank(record.get("price_band_high"))
            else "Not Available"
        )),
        ("Issue Price (₹)", _fmt_num(record.get("issue_price"), prefix="₹")),
        ("Lot Size", _fmt_num(record.get("lot_size"), suffix=" shares", decimals=0)),
        ("Issue Size", _fmt_num(record.get("issue_size_cr"), prefix="₹", suffix=" Cr")),
        ("Listing Price (₹)", _fmt_num(record.get("listing_price"), prefix="₹")),
        ("Listing Gain (%)", _fmt_num(record.get("listing_gain_pct"), suffix="%") if is_blank(record.get("listing_gain_pct")) else f"{float(record['listing_gain_pct']):+.2f}%"),
        ("Subscription (Overall)", _fmt_num(record.get("subscription_times"), suffix="×")),
        ("GMP (Unofficial)", gmp_text),
        ("GMP Quote Date", str(record.get("gmp_date")).strip() if not is_blank(record.get("gmp_date")) else "Not Available"),
        ("GMP Source", str(record.get("gmp_source")).strip() if not is_blank(record.get("gmp_source")) else "Not Available"),
        ("SEBI Obs. Date", str(record["sebi_observation_date"]) if not is_blank(record.get("sebi_observation_date")) else "Not Available"),
        ("Audit Tier", str(record.get("audit_tier") or "Not specified")),
        ("Last Verified", _fmt_date(record.get("last_verified_date"))),
    ]

    if not is_blank(record.get("estimated_gain_pct")) and not is_blank(record.get("error_pct_points")):
        kv_pairs.append(("GMP Est. Gain (%)", f"{float(record['estimated_gain_pct']):+.2f}%"))
        kv_pairs.append(("Prediction Error (pp)", f"{float(record['error_pct_points']):+.2f} pp"))

    if not is_blank(record.get("drhp_filing_date")):
        kv_pairs.append(("DRHP Filing Date", str(record["drhp_filing_date"])))
    if not is_blank(record.get("aliases")):
        kv_pairs.append(("Aliases / Also Known As", str(record["aliases"]).replace(";", ", ")))

    cards_html = "".join(
        f"<div class='detail-kv'><div class='detail-k'>{html.escape(k)}</div>"
        f"<div class='detail-v'>{html.escape(v)}</div></div>"
        for k, v in kv_pairs
    )
    st.markdown(f"<div class='detail-kv-grid'>{cards_html}</div>", unsafe_allow_html=True)

    st.caption(
        "GMP is an unofficial, unregulated over-the-counter quote. Missing or undated quotes are "
        "displayed as **Not Available** and are never estimated."
    )

    if str(record.get("gmp_conflict_flag", "")).upper() == "YES" and not is_blank(record.get("gmp_conflict_detail")):
        st.warning(f"Cross-source conflict / caveat: {record['gmp_conflict_detail']}")

    if str(record.get("effective_status") or record.get("status") or "") in {"SEBI Observations Received", "SEBI observations received"}:
        st.caption(
            "Note: **SEBI observations received** means draft offer documents passed regulatory review "
            "for comment — it is **not** a guarantee that the IPO will launch or list."
        )

    src_url = str(record.get("source_url") or "").strip()
    src_domain = str(record.get("source_domain") or "").strip()
    src_count = int(record.get("source_count") or 0)
    if src_url.startswith(("http://", "https://")):
        st.link_button("Open primary source URL", src_url, **_btn_width_kw())
    if src_domain:
        single_note = " (single source)" if bool(record.get("single_source_flag", False)) else ""
        st.caption(f"Source domains ({src_count}{single_note}): {src_domain}")

    notes = str(record.get("notes") or "").strip()
    if notes:
        with st.expander("Notes & audit history", expanded=False):
            st.write(notes)
            legacy_notes = str(record.get("legacy_notes") or "").strip()
            if legacy_notes and legacy_notes != notes:
                st.caption(f"Original legacy note (preserved): {legacy_notes}")


def _open_detail_callback(ipo_id: str) -> None:
    st.session_state["selected_ipo_id"] = ipo_id
    st.session_state["show_detail_inline"] = not _HAS_DIALOG


def _clear_detail_callback() -> None:
    st.session_state["selected_ipo_id"] = None
    st.session_state["show_detail_inline"] = False


def _clear_search_callback() -> None:
    st.session_state["global_ipo_search"] = ""
    st.session_state["selected_ipo_id"] = None
    st.session_state["show_detail_inline"] = False


if _HAS_DIALOG:
    _dialog_kwargs: dict[str, Any] = {"width": "large"}
    if _HAS_DIALOG_POSITION:
        _dialog_kwargs["position"] = "right"

    @st.dialog("IPO Record Details", **_dialog_kwargs)
    def _show_ipo_dialog(record: dict[str, Any]) -> None:
        _render_record_detail_content(record)
        st.button("Close details", on_click=_clear_detail_callback, **_btn_width_kw())
else:
    def _show_ipo_dialog(record: dict[str, Any]) -> None:
        with st.container(border=True):
            _render_record_detail_content(record)
            st.button("Close details", on_click=_clear_detail_callback, **_btn_width_kw())


def _select_search_match(ipo_id: str, master_df: pd.DataFrame) -> None:
    """Callback run when a user taps a search result (opens drawer cleanly)."""
    st.session_state["selected_ipo_id"] = ipo_id
    if _HAS_DIALOG:
        rec = get_record_by_id(master_df, ipo_id)
        if rec is not None:
            _show_ipo_dialog(rec)
    else:
        st.session_state["show_detail_inline"] = True


def render_global_search(master_df: pd.DataFrame) -> None:
    """Render the single main-page, mobile-friendly global search bar."""
    st.session_state.setdefault("global_ipo_search", "")
    st.session_state.setdefault("selected_ipo_id", None)
    st.session_state.setdefault("show_detail_inline", False)

    @st.fragment
    def _search_fragment() -> None:
        with st.container(border=True):
            hdr_c1, hdr_c2 = st.columns([4, 1], vertical_alignment="center")
            with hdr_c1:
                st.markdown(
                    "<div style='font-size:0.96rem;font-weight:700;color:#F8FAFC;'>"
                    "Global IPO Search</div>"
                    "<div style='font-size:0.80rem;color:#94A3B8;'>"
                    "Searches ALL records regardless of active section or filters "
                    "(historical, upcoming, pipeline, unavailable GMP &amp; DEMO).</div>",
                    unsafe_allow_html=True,
                )
            with hdr_c2:
                st.button(
                    "Clear search",
                    key="btn_clear_global_search",
                    on_click=_clear_search_callback,
                    disabled=not bool(st.session_state.get("global_ipo_search", "").strip()),
                    **_btn_width_kw(),
                )

            input_kw: dict[str, Any] = {
                "key": "global_ipo_search",
                "placeholder": "Search by name, alias (ixigo, FirstCry), Ltd/Limited, or IPO ID...",
                "label_visibility": "collapsed",
            }
            if _HAS_TEXT_TYPE_SEARCH:
                input_kw["type"] = "search"
            if _HAS_TEXT_LIVE:
                input_kw["live"] = "300ms"
            if _HAS_TEXT_AUTOCOMPLETE:
                input_kw["autocomplete"] = "off"

            query = st.text_input("Search all IPOs", **input_kw) or ""
            clean_q = query.strip()

            if not clean_q:
                st.caption(
                    f"Ready to search **{len(master_df)}** total records "
                    "(tip: try `Swiggy`, `ixigo`, `Bajaj Housing Finance Limited`, `Capital`, or `Demo`)."
                )
                return

            matches = search_ipos(master_df, clean_q, limit=20, include_synthetic=True)
            if not matches:
                _alert_info(
                    f"No IPO records match **\"{clean_q}\"**. Check spelling, try a shorter "
                    "partial name, an alias (like `ixigo` or `FirstCry`), or the exact `ipo_id`.",
                    title="No matching IPOs found",
                )
                return

            st.caption(f"Showing **{len(matches)}** match(es) across all records for **\"{clean_q}\"**:")

            by_id = {str(r["ipo_id"]): r for _, r in master_df.iterrows()}
            for m in matches:
                rec = by_id.get(m["ipo_id"])
                is_synth = bool(m["is_synthetic"])
                gmp_lbl = (
                    format_gmp_display(rec["gmp"], rec["gmp_status"], is_synthetic=is_synth)
                    if rec is not None
                    else GMP_NOT_AVAILABLE
                )
                ex_lbl = (m["exchanges"].replace(";", " / ") if m["exchanges"] else "—")
                status_badge_cls = "pill-synth" if is_synth else "pill-real"
                data_lbl = "SYNTHETIC DEMO" if is_synth else "REAL"
                safe_name = html.escape(m["ipo_name"])
                safe_co = html.escape(m["company_name"])
                safe_id = html.escape(m["ipo_id"])
                safe_cat = html.escape(m["category"])
                safe_yr = html.escape(m["year_label"])
                safe_st = html.escape(
                    str(rec["effective_status"]) if rec is not None and "effective_status" in rec else m["status"]
                )
                safe_ex = html.escape(ex_lbl)
                safe_gmp = html.escape(gmp_lbl)

                with st.container(border=True):
                    info_col, act_col = st.columns([3.6, 1.2], vertical_alignment="center")
                    with info_col:
                        st.markdown(
                            f"""
                            <div class="search-result-title">{safe_name}</div>
                            <div class="search-badge-row">
                                <span class="pill {status_badge_cls}"><span class="pill-dot"></span>{data_lbl}</span>
                                <span class="pill pill-info">{safe_cat}</span>
                                <span class="pill pill-muted">{safe_yr}</span>
                                <span class="pill pill-muted">{safe_st}</span>
                                <span class="pill pill-muted">{safe_ex}</span>
                            </div>
                            <div class="search-result-meta">
                                {safe_co} · GMP: <strong>{safe_gmp}</strong> · ID: <code>{safe_id}</code>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    with act_col:
                        st.button(
                            "View details",
                            key=f"search_open_{m['ipo_id']}",
                            on_click=_select_search_match,
                            args=(m["ipo_id"], master_df),
                            type="primary" if not is_synth else "secondary",
                            **_btn_width_kw(),
                        )

    _search_fragment()

    # Inline fallback only when st.dialog is unavailable (older Streamlit <1.37)
    if not _HAS_DIALOG and st.session_state.get("show_detail_inline") and st.session_state.get("selected_ipo_id"):
        rec = get_record_by_id(master_df, str(st.session_state["selected_ipo_id"]))
        if rec is not None:
            _show_ipo_dialog(rec)


def append_master_ipo_record(
    master_path: Path,
    *,
    ipo_name: str,
    company_name: str,
    category: str,
    exchanges: list[str],
    status: str,
    date_confidence: str,
    opening_date: date | None,
    closing_date: date | None,
    listing_date: date | None,
    issue_price: float | None,
    listing_price: float | None,
    subscription_times: float | None,
    gmp_available: bool,
    gmp: float | None,
    gmp_date: date | None,
    gmp_source: str,
    data_status: str,
    source_url: str,
    notes: str,
) -> dict[str, Any]:
    """Validate via ``src.schema`` and atomically append ONLY to ``data/ipo_master.csv``.

    Never modifies ``data/ipo_data.csv``.
    """
    clean_name = ipo_name.strip()
    clean_company = company_name.strip()
    clean_url = source_url.strip()
    clean_notes = notes.strip()
    clean_gmp_src = gmp_source.strip()

    if not clean_name or not clean_company:
        raise ValueError("IPO name and Company name are required.")
    if clean_url and not clean_url.startswith(("http://", "https://")):
        raise ValueError("Source URL must start with http:// or https:// (or be left blank).")

    is_synth = data_status == "SYNTHETIC"
    open_str = opening_date.strftime("%Y-%m-%d") if opening_date else ""
    close_str = closing_date.strftime("%Y-%m-%d") if closing_date else ""
    list_str = listing_date.strftime("%Y-%m-%d") if listing_date else ""
    gmp_date_str = gmp_date.strftime("%Y-%m-%d") if gmp_date else ""
    ex_norm = normalize_exchanges(";".join(exchanges)) if exchanges else ""

    if gmp_available and gmp is not None:
        gmp_val: float | str = float(gmp)
        gmp_status = "SYNTHETIC" if is_synth else "AVAILABLE"
        gmp_prec = "SYNTHETIC" if is_synth else ("EXACT_DATE" if gmp_date else "PRE_LISTING_WINDOW")
        gmp_conf = "SYNTHETIC" if is_synth else "NO"
    else:
        gmp_val = ""
        gmp_status = "UNAVAILABLE"
        gmp_prec = "UNAVAILABLE"
        gmp_conf = "UNAVAILABLE"

    parsed_domain = urlparse(clean_url).netloc.removeprefix("www.") if clean_url else ""
    est_listing = (float(issue_price) + float(gmp)) if (issue_price is not None and gmp_available and gmp is not None) else ""
    est_gain = (float(gmp) / float(issue_price) * 100.0) if (issue_price and issue_price > 0 and gmp_available and gmp is not None) else ""
    act_gain = ((float(listing_price) - float(issue_price)) / float(issue_price) * 100.0) if (issue_price and issue_price > 0 and listing_price is not None) else ""
    err_pp = (float(act_gain) - float(est_gain)) if (est_gain != "" and act_gain != "") else ""

    new_id = generate_ipo_id(
        clean_name,
        clean_company,
        open_str or None,
        list_str or None,
        is_synthetic=is_synth,
    )

    new_row: dict[str, Any] = {col: "" for col in MASTER_COLUMNS}
    new_row.update(
        {
            "ipo_id": new_id,
            "ipo_name": clean_name,
            "company_name": clean_company,
            "normalized_name": normalize_company_name(clean_company),
            "aliases": extract_aliases(clean_name, clean_company),
            "issue_type": "IPO",
            "category": "DEMO" if is_synth else category,
            "exchanges": ex_norm,
            "data_status": data_status,
            "is_synthetic": is_synth,
            "legacy_46_ref": False,
            "legacy_source": "",
            "opening_date": open_str,
            "closing_date": close_str,
            "listing_date": list_str,
            "date_confidence": date_confidence,
            "status": status,
            "status_source": "user_entered",
            "issue_price": "" if issue_price is None else float(issue_price),
            "listing_price": "" if listing_price is None else float(listing_price),
            "listing_price_exchange": "NSE" if ("NSE" in ex_norm and listing_price is not None) else "",
            "listing_gain_pct": act_gain,
            "subscription_times": "" if subscription_times is None else float(subscription_times),
            "gmp": gmp_val,
            "gmp_is_unofficial": True,
            "gmp_status": gmp_status,
            "gmp_date": gmp_date_str,
            "gmp_date_precision": gmp_prec,
            "gmp_source": clean_gmp_src or parsed_domain,
            "gmp_conflict_flag": gmp_conf,
            "estimated_listing_price": est_listing,
            "estimated_gain_pct": est_gain,
            "error_pct_points": err_pp,
            "source_url": clean_url,
            "source_domain": "N/A (synthetic)" if is_synth else parsed_domain,
            "source_count": 0 if is_synth else (1 if parsed_domain else 0),
            "single_source_flag": (not is_synth) and bool(parsed_domain),
            "source_url_type": "SYNTHETIC_NA" if is_synth else ("DIRECT_URL" if clean_url else "UNPROVIDED"),
            "audit_tier": "SYNTHETIC_DEMO" if is_synth else "USER_ENTERED",
            "verification_status": "SYNTHETIC_DEMO" if is_synth else "USER_ENTERED_UNVERIFIED",
            "nse_open_check_status": "SYNTHETIC_NA" if is_synth else "USER_ENTERED",
            "last_verified_date": "",
            "notes": clean_notes,
            "legacy_notes": "",
        }
    )

    existing = load_master(master_path, validate_rows=False)
    combined = pd.concat([existing, pd.DataFrame([new_row], columns=MASTER_COLUMNS)], ignore_index=True)
    validated = validate_master(combined)
    save_master(validated, master_path, validate_rows=False)
    return {
        "ipo_id": new_id,
        "ipo_name": clean_name,
        "data_status": data_status,
        "gmp_text": format_gmp_display(gmp_val, gmp_status, is_synthetic=is_synth),
    }


def render_add_ipo_section(master_path: Path, active_scope: str) -> None:
    """Render an optional form that appends ONLY to ``data/ipo_master.csv``."""
    form_keys = (
        "add_ipo_name",
        "add_company_name",
        "add_category",
        "add_exchanges",
        "add_status",
        "add_date_conf",
        "add_data_status",
        "add_open_date",
        "add_close_date",
        "add_list_date",
        "add_issue_price",
        "add_list_price",
        "add_sub_times",
        "add_gmp_unavail",
        "add_gmp",
        "add_gmp_obs_date",
        "add_gmp_source",
        "add_source_url",
        "add_notes",
    )
    if st.session_state.pop("reset_add_ipo_fields", False):
        for widget_key in form_keys:
            st.session_state.pop(widget_key, None)

    feedback = st.session_state.pop("add_ipo_feedback", None)
    if feedback:
        scope_hint = ""
        if active_scope == "REAL IPOs Only" and feedback["data_status"] == "SYNTHETIC":
            scope_hint = " Switch **Data Integrity Scope** to view SYNTHETIC rows."
        elif active_scope == "SYNTHETIC Demo Only" and feedback["data_status"] == "REAL":
            scope_hint = " Switch **Data Integrity Scope** to view REAL rows."
        _alert_success(
            f"Saved **{feedback['ipo_name']}** (`{feedback['ipo_id']}`, {feedback['data_status']}, "
            f"GMP: {feedback['gmp_text']}) to `data/ipo_master.csv`.{scope_hint}",
            title="IPO saved to master database",
        )

    with st.expander("Add a new IPO / company (saves to ipo_master.csv only)", expanded=False):
        st.caption(
            "Validates via `src/schema.py` and appends atomically to **`data/ipo_master.csv`**. "
            "The original `data/ipo_data.csv` remains read-only and untouched. Note: on Streamlit "
            "Community Cloud, local disk writes reset on restart unless committed to GitHub."
        )
        with st.form("add_ipo_form", clear_on_submit=False):
            r1_c1, r1_c2 = st.columns(2)
            with r1_c1:
                ipo_name = st.text_input("IPO name *", key="add_ipo_name", placeholder="e.g., Example Tech IPO")
            with r1_c2:
                company_name = st.text_input("Company name *", key="add_company_name", placeholder="e.g., Example Tech Ltd")

            r2_c1, r2_c2, r2_c3, r2_c4 = st.columns(4)
            with r2_c1:
                category = st.selectbox("Category *", options=["Mainboard", "SME"], key="add_category")
            with r2_c2:
                exchanges = st.multiselect("Exchange(s)", options=["NSE", "BSE"], default=["NSE", "BSE"], key="add_exchanges")
            with r2_c3:
                status = st.selectbox("Status *", options=sorted(VALID_STATUSES), index=sorted(VALID_STATUSES).index("Upcoming"), key="add_status")
            with r2_c4:
                data_status = st.selectbox("Data status *", options=["REAL", "SYNTHETIC"], key="add_data_status")

            r3_c1, r3_c2, r3_c3, r3_c4 = st.columns(4)
            with r3_c1:
                opening_date = st.date_input("Opening date", value=None, format="YYYY-MM-DD", key="add_open_date")
            with r3_c2:
                closing_date = st.date_input("Closing date", value=None, format="YYYY-MM-DD", key="add_close_date")
            with r3_c3:
                listing_date = st.date_input("Listing date", value=None, format="YYYY-MM-DD", key="add_list_date")
            with r3_c4:
                date_conf = st.selectbox("Date confidence", options=sorted(VALID_DATE_CONFIDENCE), index=2, key="add_date_conf")

            r4_c1, r4_c2, r4_c3 = st.columns(3)
            with r4_c1:
                issue_price = st.number_input("Issue price (₹, blank if unknown)", min_value=0.01, value=None, step=1.0, format="%.2f", key="add_issue_price")
            with r4_c2:
                listing_price = st.number_input("Listing price (₹, blank if unlisted)", min_value=0.01, value=None, step=1.0, format="%.2f", key="add_list_price")
            with r4_c3:
                subscription_times = st.number_input("Subscription (×, blank if unknown)", min_value=0.0, value=None, step=0.1, format="%.2f", key="add_sub_times")

            gmp_unavailable = st.checkbox("GMP unavailable / no dated source (save as Not Available)", value=True, key="add_gmp_unavail")
            g1, g2, g3 = st.columns(3)
            with g1:
                gmp = st.number_input("Unofficial GMP (₹)", value=0.0, step=1.0, format="%.2f", key="add_gmp", disabled=gmp_unavailable)
            with g2:
                gmp_date = st.date_input("GMP observation date", value=None, format="YYYY-MM-DD", key="add_gmp_obs_date", disabled=gmp_unavailable)
            with g3:
                gmp_source = st.text_input("GMP source domain", key="add_gmp_source", placeholder="e.g., investorgain.com", disabled=gmp_unavailable)

            r5_c1, r5_c2 = st.columns(2)
            with r5_c1:
                source_url = st.text_input("Direct source URL", key="add_source_url", placeholder="https://...")
            with r5_c2:
                notes = st.text_input("Notes", key="add_notes", placeholder="Optional source or audit context")

            submitted = st.form_submit_button("Save IPO to master database", type="primary", **_btn_width_kw())

        if submitted:
            try:
                saved = append_master_ipo_record(
                    master_path,
                    ipo_name=ipo_name,
                    company_name=company_name,
                    category=category,
                    exchanges=exchanges,
                    status=status,
                    date_confidence=date_conf,
                    opening_date=opening_date,
                    closing_date=closing_date,
                    listing_date=listing_date,
                    issue_price=issue_price,
                    listing_price=listing_price,
                    subscription_times=subscription_times,
                    gmp_available=not gmp_unavailable,
                    gmp=None if gmp_unavailable else gmp,
                    gmp_date=None if gmp_unavailable else gmp_date,
                    gmp_source="" if gmp_unavailable else gmp_source,
                    data_status=data_status,
                    source_url=source_url,
                    notes=notes,
                )
            except (FileNotFoundError, ValueError) as exc:
                _alert_error(f"Could not save IPO:\n\n{exc}", title="Validation error")
            else:
                get_master_dataset.clear()
                get_legacy_integrity_summary.clear()
                st.session_state["add_ipo_feedback"] = saved
                st.session_state["reset_add_ipo_fields"] = True
                st.rerun()


def style_comparison_table(table_df: pd.DataFrame) -> pd.io.formats.style.Styler:
    """Apply FinTech color cues to status, error, and directional columns."""

    def status_style(val: str) -> str:
        if val == "REAL":
            return "color: #34D399; font-weight: 700; background-color: rgba(16, 185, 129, 0.14);"
        if val == "SYNTHETIC":
            return "color: #FBBF24; font-weight: 700; background-color: rgba(245, 158, 11, 0.16);"
        return ""

    def error_style(val: float) -> str:
        if val > 0:
            return "color: #34D399; font-weight: 600;"
        if val < 0:
            return "color: #FB7185; font-weight: 600;"
        return "color: #CBD5E1;"

    def direction_style(val: str) -> str:
        if val == "Hit":
            return "color: #34D399; font-weight: 700;"
        return "color: #FB7185; font-weight: 700;"

    return (
        table_df.style
        .map(status_style, subset=["Data Status"])
        .map(error_style, subset=["Estimated Gain (%)", "Actual Gain (%)", "Prediction Error (pp)"])
        .map(direction_style, subset=["Direction"])
    )


def render_kpi_cards(kpis: dict[str, float | int]) -> None:
    """Render the four primary GMP Reality Checker KPI cards."""
    gain_class = "kpi-pos" if kpis["avg_actual_gain_pct"] >= 0 else "kpi-neg"
    bias_class = "kpi-pos" if kpis["bias_pp"] >= 0 else "kpi-neg"
    bias_note = "GMP underestimated listings" if kpis["bias_pp"] >= 0 else "GMP overestimated listings"

    if kpis["directional_accuracy_pct"] >= 70:
        acc_color, acc_text_cls = "#10B981", "kpi-pos"
    elif kpis["directional_accuracy_pct"] >= 50:
        acc_color, acc_text_cls = "#F59E0B", "kpi-amber"
    else:
        acc_color, acc_text_cls = "#F43F5E", "kpi-neg"

    scope_sub = (
        f"<span class='kpi-pos'>{kpis['real_count']} REAL</span>"
        f" · <span class='kpi-amber'>{kpis['synthetic_count']} SYNTHETIC</span>"
    )

    cards_html = f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-accent" style="background: linear-gradient(90deg, #38BDF8, #0EA5E9);"></div>
            <div class="kpi-label">GMP-Analysed IPOs</div>
            <div class="kpi-value">{kpis['total_ipos']}</div>
            <div class="kpi-sub">{scope_sub}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-accent" style="background: linear-gradient(90deg, #38BDF8, #6366F1);"></div>
            <div class="kpi-label">Average GMP (Unofficial)</div>
            <div class="kpi-value">₹{kpis['avg_gmp']:,.2f}</div>
            <div class="kpi-sub">Avg Est. Gain: <span class="kpi-cyan">{kpis['avg_est_gain_pct']:+.2f}%</span></div>
        </div>
        <div class="kpi-card">
            <div class="kpi-accent" style="background: linear-gradient(90deg, #10B981, #059669);"></div>
            <div class="kpi-label">Avg Actual Listing Gain</div>
            <div class="kpi-value {gain_class}">{kpis['avg_actual_gain_pct']:+.2f}%</div>
            <div class="kpi-sub">Avg Bias: <span class="{bias_class}">{kpis['bias_pp']:+.2f} pp</span> ({bias_note})</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-accent" style="background: linear-gradient(90deg, {acc_color}, {acc_color}AA);"></div>
            <div class="kpi-label">GMP Prediction Accuracy</div>
            <div class="kpi-value {acc_text_cls}">{kpis['directional_accuracy_pct']:.1f}%</div>
            <div class="kpi-sub">Directional hit rate ({kpis['directional_hits']}/{kpis['total_ipos']}) · MAE: <strong>{kpis['mae_pp']:.2f} pp</strong></div>
        </div>
    </div>
    """
    st.markdown(cards_html, unsafe_allow_html=True)


def render_insight_strip(df: pd.DataFrame, kpis: dict[str, float | int]) -> None:
    """Render concise analytical takeaways computed strictly from filtered analytics data."""
    work = enrich_for_display(df)
    top_beat = work.loc[work["error_pct_points"].idxmax()]
    top_miss = work.loc[work["error_pct_points"].idxmin()]

    beat_name = html.escape(str(top_beat["short_name"]))
    miss_name = html.escape(str(top_miss["short_name"]))
    beat_tag = " <span style='color:#FBBF24'>[DEMO]</span>" if top_beat["data_status"] == "SYNTHETIC" else ""
    miss_tag = " <span style='color:#FBBF24'>[DEMO]</span>" if top_miss["data_status"] == "SYNTHETIC" else ""

    strip_html = f"""
    <div class="insight-grid">
        <div class="insight-card">
            <div class="insight-kicker">Largest Positive Surprise</div>
            <div class="insight-text">
                <strong>{beat_name}</strong>{beat_tag} listed
                <span class="kpi-pos">{top_beat['error_pct_points']:+.2f} pp</span> vs. GMP estimate
                (Est. {top_beat['estimated_gain_pct']:+.2f}% → Actual {top_beat['actual_gain_pct']:+.2f}%).
            </div>
        </div>
        <div class="insight-card">
            <div class="insight-kicker">Largest Downside Deviation</div>
            <div class="insight-text">
                <strong>{miss_name}</strong>{miss_tag} listed
                <span class="kpi-neg">{top_miss['error_pct_points']:+.2f} pp</span> vs. GMP estimate
                (Est. {top_miss['estimated_gain_pct']:+.2f}% → Actual {top_miss['actual_gain_pct']:+.2f}%).
            </div>
        </div>
        <div class="insight-card">
            <div class="insight-kicker">Error Dispersion (RMSE &amp; MAE)</div>
            <div class="insight-text">
                Average absolute miss is <strong>{kpis['mae_pp']:.2f} pp</strong> with RMSE of
                <strong>{kpis['rmse_pp']:.2f} pp</strong> across the selected {kpis['total_ipos']} IPO(s).
            </div>
        </div>
    </div>
    """
    st.markdown(strip_html, unsafe_allow_html=True)


def _reset_filters_callback() -> None:
    st.session_state["filter_scope"] = "All (REAL + SYNTHETIC)"
    st.session_state["filter_section"] = "All IPOs (2020+)"
    st.session_state["filter_years"] = []
    st.session_state["filter_categories"] = []
    st.session_state["filter_exchanges"] = []
    st.session_state["filter_statuses"] = []


def main() -> None:
    try:
        file_mtime = MASTER_DATA_PATH.stat().st_mtime
        master_raw = get_master_dataset(str(MASTER_DATA_PATH), file_mtime)
    except (FileNotFoundError, ValueError) as exc:
        _alert_error(
            f"Could not load master IPO dataset from `{MASTER_DATA_PATH.name}`:\n\n{exc}",
            title="Dataset Load Error",
        )
        st.stop()

    now_ist = now_in_ist()
    master_df = enrich_master_for_display(master_raw, now_ist=now_ist)

    legacy_check = get_legacy_integrity_summary(
        str(MASTER_DATA_PATH),
        file_mtime,
        str(LEGACY_DATA_PATH),
        str(UNAVAILABLE_AUDIT_PATH),
    )

    # Initialize filter keys once
    st.session_state.setdefault("filter_scope", "All (REAL + SYNTHETIC)")
    st.session_state.setdefault("filter_section", "All IPOs (2020+)")
    st.session_state.setdefault("filter_years", [])
    st.session_state.setdefault("filter_categories", [])
    st.session_state.setdefault("filter_exchanges", [])
    st.session_state.setdefault("filter_statuses", [])

    total_master = len(master_df)
    total_real_master = int((master_df["data_status"] == "REAL").sum())
    total_synth_master = int((master_df["data_status"] == "SYNTHETIC").sum())
    total_unavail_gmp = int((master_df["gmp_status"] == "UNAVAILABLE").sum())

    # ── Sidebar Controls (Filters Only — Search Lives on Main Page!) ───────────
    with st.sidebar:
        st.markdown(
            "<div style='font-size:0.72rem;font-weight:700;letter-spacing:0.12em;"
            "text-transform:uppercase;color:#38BDF8;'>Directory &amp; Analytics Filters</div>"
            "<div style='font-size:1.1rem;font-weight:800;color:#F8FAFC;margin-bottom:0.65rem;'>"
            "Filter Portfolio View</div>",
            unsafe_allow_html=True,
        )

        scope_option = st.radio(
            "Data Integrity Scope",
            options=SCOPE_OPTIONS,
            key="filter_scope",
            help=(
                "Separate REAL market records from SYNTHETIC demo data before reading KPIs. "
                "Global Search on the main page always searches ALL records."
            ),
        )

        year_options = get_year_options(master_df)
        category_options = sorted(master_df["category"].dropna().astype(str).unique().tolist())
        exchange_options = get_exchange_options(master_df)
        status_options = sorted(master_df["effective_status"].dropna().astype(str).unique().tolist())

        selected_years = st.multiselect(
            "Year",
            options=year_options,
            key="filter_years",
            placeholder="All years (incl. Date not announced)",
        )
        selected_categories = st.multiselect(
            "Category",
            options=category_options,
            key="filter_categories",
            placeholder="All categories",
        )
        selected_exchanges = st.multiselect(
            "Exchange",
            options=exchange_options,
            key="filter_exchanges",
            placeholder="All exchanges (NSE / BSE)",
        )
        selected_statuses = st.multiselect(
            "Status (IST)",
            options=status_options,
            key="filter_statuses",
            placeholder="All statuses",
        )

        st.button("Reset all filters", on_click=_reset_filters_callback, **_btn_width_kw())

        legacy_badge = (
            f"<span style='color:#34D399;'>✓ {legacy_check['legacy_real_matched']}/{legacy_check['legacy_real_expected']} intact</span>"
            if legacy_check.get("ok")
            else "<span style='color:#FB7185;'>Check mismatch</span>"
        )
        st.markdown(
            f"""
            <div class="sidebar-box">
                <strong>Master Dataset Snapshot</strong><br>
                File: <code>data/ipo_master.csv</code><br>
                Total Records: <strong>{total_master}</strong>
                (<span style="color:#34D399;">{total_real_master} REAL</span>,
                 <span style="color:#FBBF24;">{total_synth_master} SYNTHETIC</span>)<br>
                GMP Not Available: <strong>{total_unavail_gmp}</strong><br>
                Legacy 46 Check: {legacy_badge}<br>
                Status Clock: <strong>{now_ist.strftime('%d %b %Y, %H:%M IST')}</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Hero Header ────────────────────────────────────────────────────────────
    st.markdown(
        f"""
        <div class="hero-card">
            <div>
                <div class="hero-eyebrow">Indian Primary Markets · Master Directory &amp; GMP Audit</div>
                <h1 class="hero-title">IPO GMP Reality Checker</h1>
                <p class="hero-subtitle">
                    Search historical, upcoming, and pipeline Indian IPOs — and benchmark unofficial
                    Grey Market Premium (GMP) quotes against actual exchange listing prices.
                </p>
            </div>
            <div class="hero-badges">
                <span class="pill pill-real"><span class="pill-dot"></span>{total_real_master} REAL</span>
                <span class="pill pill-synth"><span class="pill-dot"></span>{total_synth_master} SYNTHETIC DEMO</span>
                <span class="pill pill-info">{now_ist.strftime('%d %b %Y IST')}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ── Global Search (ALWAYS Visible on Main Page — Mobile & Desktop Fixed) ───
    render_global_search(master_df)

    # ── Dashboard Section Switcher ─────────────────────────────────────────────
    section_counts = count_sections(master_df, now_ist=now_ist)
    st.markdown("<div class='section-title'>Browse IPO Sections</div>", unsafe_allow_html=True)

    if _HAS_SEGMENTED:
        selected_section = st.segmented_control(
            "Dashboard section",
            options=list(DASHBOARD_SECTIONS),
            key="filter_section",
            format_func=lambda s: f"{s} ({section_counts.get(s, 0)})",
            label_visibility="collapsed",
        )
        if not selected_section:
            selected_section = "All IPOs (2020+)"
    else:
        selected_section = st.radio(
            "Dashboard section",
            options=list(DASHBOARD_SECTIONS),
            key="filter_section",
            horizontal=True,
            format_func=lambda s: f"{s} ({section_counts.get(s, 0)})",
            label_visibility="collapsed",
        )

    # Filter master dataset
    filtered_master = filter_master_directory(
        master_df,
        section=selected_section,
        scope=scope_option,
        years=selected_years,
        categories=selected_categories,
        exchanges=selected_exchanges,
        statuses=selected_statuses,
        now_ist=now_ist,
    )

    # Active filter summary caption (helps mobile users when sidebar is collapsed)
    active_parts = [f"Section: **{selected_section}**", f"Scope: **{scope_option}**"]
    if selected_years:
        active_parts.append(f"Year: **{', '.join(selected_years)}**")
    if selected_categories:
        active_parts.append(f"Category: **{', '.join(selected_categories)}**")
    if selected_exchanges:
        active_parts.append(f"Exchange: **{', '.join(selected_exchanges)}**")
    if selected_statuses:
        active_parts.append(f"Status: **{', '.join(selected_statuses)}**")
    st.caption(" · ".join(active_parts) + f" · **{len(filtered_master)}** matching record(s)")

    if selected_section == "Open IPOs" and filtered_master.empty:
        _alert_info(
            f"No Mainboard or SME IPOs are open for bidding as of **{now_ist.strftime('%d %b %Y')}** (IST). "
            "Check **Upcoming IPOs** or **IPO Pipeline / DRHP** for confirmed upcoming and active SEBI filings.",
            title="No Open IPOs Today",
        )
    elif selected_section == "Upcoming IPOs":
        st.caption(
            "**Confirmed Upcoming** issues have announced dates. **Expected / Watchlist** companies "
            "have **not** filed a public DRHP yet — dates are **not announced** and GMP is **Not Available**."
        )
    elif selected_section == "IPO Pipeline / DRHP":
        st.caption(
            "Companies with documented DRHP/UDRHP/RHP filings. **SEBI Observations Received** is not a "
            "guaranteed IPO launch or listing approval."
        )
    elif selected_section == "Postponed / Withdrawn":
        st.caption(
            "Includes lapsed, expired, or withdrawn filings (including pre-2020 Bajaj Energy 2019 filing, "
            "which is **excluded** from **All IPOs (2020+)** and **Historical IPOs**)."
        )

    # Synthetic warning banner whenever synthetic rows enter active view
    synth_in_view = int((filtered_master["data_status"] == "SYNTHETIC").sum()) if not filtered_master.empty else 0
    if synth_in_view > 0:
        st.markdown(
            f"""
            <div class="synth-banner">
                <strong>Data Integrity Notice:</strong> Your active view includes
                <strong>{synth_in_view} SYNTHETIC demo record(s)</strong> (marked
                <span style="color:#FBBF24;font-weight:700;">[DEMO]</span>). For real market
                conclusions, switch <strong>Data Integrity Scope</strong> in the sidebar to
                <strong>REAL IPOs Only</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_add_ipo_section(MASTER_DATA_PATH, scope_option)

    # ── Master IPO Directory Table ─────────────────────────────────────────────
    st.markdown(
        "<div class='section-title'>IPO Directory</div>"
        "<div class='section-subtitle'>All matching records from <code>data/ipo_master.csv</code> "
        "(missing GMP is shown as <strong>Not Available</strong>; missing dates as <strong>Date not announced</strong>).</div>",
        unsafe_allow_html=True,
    )

    if filtered_master.empty:
        _alert_info(
            "No IPO records match the current section and filter combination. "
            "Use **Reset all filters** in the sidebar or search globally above.",
            title="No records in this view",
        )
    else:
        dir_df = build_directory_table(filtered_master, now_ist=now_ist)
        st.dataframe(
            dir_df,
            column_config={
                "Issue Price (₹)": st.column_config.NumberColumn(format="₹%.2f"),
                "Listing Price (₹)": st.column_config.NumberColumn(format="₹%.2f"),
                "Listing Gain (%)": st.column_config.NumberColumn(format="%+.2f%%"),
                "Subscription (×)": st.column_config.NumberColumn(format="%.2f×"),
                "Source URL": st.column_config.LinkColumn("Source URL", display_text="Open"),
            },
            **_df_kwargs("Filtered Indian IPO master directory including status, exchanges, verification dates, and unofficial GMP"),
        )

        # Quick inspect selector for directory rows (complements Global Search tapping)
        with st.container(horizontal=True, vertical_alignment="bottom") if _supports_param(st.container, "horizontal") else st.container():
            id_labels = {
                str(r["ipo_id"]): f"{r['ipo_name']} ({r['year_label']} · {r['category']} · {r['effective_status']})"
                + (" [DEMO]" if bool(r["is_synthetic"]) else "")
                for _, r in filtered_master.iterrows()
            }
            chosen_id = st.selectbox(
                "Inspect a record from this directory",
                options=list(id_labels.keys()),
                index=None,
                format_func=lambda x: id_labels.get(x, x),
                placeholder="Pick an IPO to view full details...",
                key="directory_inspect_select",
            )
            if st.button(
                "Open selected IPO",
                disabled=chosen_id is None,
                on_click=_select_search_match,
                args=(chosen_id or "", master_df),
                key="btn_open_dir_record",
            ):
                pass

    # ── GMP Reality Checker Analytics (Preserved Legacy Math) ──────────────────
    analytics_df = master_to_gmp_analytics_df(filtered_master)
    excluded_from_gmp = len(filtered_master) - len(analytics_df)

    st.markdown(
        "<div class='section-title'>GMP Reality Checker Analytics</div>"
        "<div class='section-subtitle'>Evaluates unofficial GMP-implied returns against actual "
        "exchange listing open prices using <code>src/calculations.py</code>.</div>",
        unsafe_allow_html=True,
    )

    if excluded_from_gmp > 0:
        st.caption(
            f"**{excluded_from_gmp}** record(s) in the active directory view (e.g., GMP **Not Available** "
            "or not yet listed) are shown above in the directory and search, and excluded from GMP "
            "prediction-error metrics so no values are ever fabricated."
        )

    if analytics_df.empty:
        _alert_info(
            "No listed IPOs with numeric GMP are present in the current filter selection. "
            "Switch to **All IPOs (2020+)** or **Mainboard IPOs** to view GMP prediction analytics.",
            title="No GMP analytics rows in view",
        )
    else:
        kpis = compute_kpis(analytics_df)
        render_kpi_cards(kpis)
        render_insight_strip(analytics_df, kpis)

        tab_gains, tab_context = st.tabs(
            ["Estimated vs Actual Gains", "Price Levels & Subscription Context"]
        )

        with tab_gains:
            col_left, col_right = st.columns([1.22, 1.0], gap="large")
            with col_left:
                st.markdown("**Estimated vs Actual Listing Gain (%)**")
                st.caption("Sky cyan = GMP-implied gain · Emerald = Actual listing gain · Amber hatched = SYNTHETIC demo")
                st.plotly_chart(
                    build_gain_comparison_chart(analytics_df),
                    **_chart_kwargs("Grouped bar chart comparing GMP-estimated gain percent against actual listing gain percent"),
                )
            with col_right:
                st.markdown("**Prediction Error (Actual − Estimated, pp)**")
                st.caption("Positive (green) = listed above GMP estimate · Negative (rose) = listed below GMP estimate")
                st.plotly_chart(
                    build_error_chart(analytics_df),
                    **_chart_kwargs("Horizontal diverging bar chart showing GMP prediction error in percentage points"),
                )

        with tab_context:
            col_price, col_sub = st.columns([1.15, 1.0], gap="large")
            with col_price:
                hdr_c1, hdr_c2 = st.columns([2.2, 1.0])
                with hdr_c1:
                    st.markdown("**Issue → Estimated → Actual Price (₹)**")
                with hdr_c2:
                    use_log = st.toggle("Log scale", value=True, help="Helps compare low-priced and high-priced IPOs side by side.")
                st.caption("Toggle log scale to compare ₹30 issues alongside ₹1,960 issues clearly.")
                st.plotly_chart(
                    build_price_comparison_chart(analytics_df, log_scale=use_log),
                    **_chart_kwargs("Dumbbell chart showing issue price, GMP-estimated price, and actual listing price in INR"),
                )
            with col_sub:
                st.markdown("**Subscription Multiple vs Actual Listing Gain**")
                st.caption("Explores whether higher investor demand aligns with stronger listing gains.")
                scatter_df = analytics_df.dropna(subset=["subscription_times"]).copy()
                if scatter_df.empty:
                    st.caption("No records with subscription figures in this view.")
                else:
                    st.plotly_chart(
                        build_subscription_scatter(scatter_df),
                        **_chart_kwargs("Scatter plot comparing subscription multiple against actual listing gain percent"),
                    )

        # ── Comparison Table & Download ────────────────────────────────────────
        tbl_hdr_left, tbl_hdr_right = st.columns([3, 1], vertical_alignment="bottom")
        with tbl_hdr_left:
            st.markdown(
                "<div class='section-title'>GMP Comparison Table</div>"
                "<div class='section-subtitle'>Full side-by-side breakdown computed by <code>src/calculations.py</code>.</div>",
                unsafe_allow_html=True,
            )
        with tbl_hdr_right:
            table_df = build_comparison_table(analytics_df)
            csv_bytes = table_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Comparison CSV",
                data=csv_bytes,
                file_name="ipo_gmp_comparison.csv",
                mime="text/csv",
                **_btn_width_kw(),
            )

        st.dataframe(
            style_comparison_table(table_df),
            column_config={
                "Issue Price (₹)": st.column_config.NumberColumn(format="₹%.2f"),
                "GMP (₹)": st.column_config.NumberColumn(format="₹%.2f"),
                "Estimated Listing (₹)": st.column_config.NumberColumn(format="₹%.2f"),
                "Actual Listing (₹)": st.column_config.NumberColumn(format="₹%.2f"),
                "Estimated Gain (%)": st.column_config.NumberColumn(format="%+.2f%%"),
                "Actual Gain (%)": st.column_config.NumberColumn(format="%+.2f%%"),
                "Prediction Error (pp)": st.column_config.NumberColumn(format="%+.2f pp"),
            },
            **_df_kwargs("GMP reality checker comparison table with estimated vs actual listing gains and errors"),
        )

        # ── Methodology Section ────────────────────────────────────────────────
        st.markdown(
            "<div class='section-title'>How GMP Predictions Are Calculated</div>"
            "<div class='section-subtitle'>Transparent formulas from <code>src/calculations.py</code>.</div>",
            unsafe_allow_html=True,
        )

        m_col1, m_col2 = st.columns(2, gap="large")
        with m_col1:
            st.markdown(
                """
                <div class="method-card">
                    <h4>1. Core Pricing &amp; Return Formulas</h4>
                    <div class="formula-box">
                        <span class="fname">Estimated Listing Price</span> = Issue Price + GMP
                    </div>
                    <div class="formula-box">
                        <span class="fname">Estimated Listing Gain %</span> = (GMP ÷ Issue Price) × 100
                    </div>
                    <div class="formula-box">
                        <span class="fname">Actual Listing Gain %</span> = ((Actual Listing Price − Issue Price) ÷ Issue Price) × 100
                    </div>
                    <div class="formula-box">
                        <span class="fname">Prediction Error (pp)</span> = Actual Gain % − Estimated Gain %
                    </div>
                    <p class="method-note">
                        Positive error means the stock listed <em>above</em> the GMP estimate; negative
                        error means it listed <em>below</em> the GMP estimate.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with m_col2:
            st.markdown(
                f"""
                <div class="method-card">
                    <h4>2. Accuracy Metrics &amp; Caveats</h4>
                    <div class="formula-box">
                        <span class="fname">Directional Accuracy %</span> = (Direction Hits ÷ Total IPOs) × 100
                    </div>
                    <div class="formula-box">
                        <span class="fname">MAE (pp)</span> = Mean(|Actual Gain % − Estimated Gain %|)
                    </div>
                    <div class="formula-box">
                        <span class="fname">RMSE (pp)</span> = √Mean((Actual Gain % − Estimated Gain %)²)
                    </div>
                    <p class="method-note">
                        GMP is an <em>unofficial, unregulated OTC quote</em>. Unavailable quotes are
                        shown as <strong>Not Available</strong> and excluded from error metrics.
                        Across <strong>{total_real_master} REAL</strong> records in the master database,
                        treat outputs as educational analysis—not investment advice.
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # ── Source Notes & Audit Trail ─────────────────────────────────────────
        with st.expander("Source Notes & Data Audit Trail (dates, verification & URLs)", expanded=False):
            audit_df = pd.DataFrame(
                {
                    "IPO ID": analytics_df["ipo_id"],
                    "IPO Name": analytics_df["ipo_name"],
                    "Company": analytics_df["company_name"],
                    "Listing Date": analytics_df["listing_date"].dt.strftime("%Y-%m-%d"),
                    "Subscription (×)": analytics_df["subscription_times"].astype(float),
                    "Status": analytics_df["data_status"],
                    "GMP Obs. Date": analytics_df["gmp_observation_date"].fillna("UNAVAILABLE"),
                    "Date Precision": analytics_df["gmp_date_precision"].fillna(""),
                    "Verification": analytics_df["verification_status"].fillna(""),
                    "Source Domain(s)": analytics_df["source_domain"].fillna(""),
                    "Source URL": analytics_df["source_url"].fillna(""),
                    "Notes": analytics_df["notes"].fillna(""),
                }
            )
            st.dataframe(
                audit_df,
                column_config={
                    "Subscription (×)": st.column_config.NumberColumn(format="%.2f×"),
                    "Source URL": st.column_config.LinkColumn("Source URL", display_text="Open source"),
                },
                **_df_kwargs("Source audit trail with listing dates, GMP observation dates, and direct URLs"),
            )

    # ── Footer ─────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div class="app-footer">
            <span><strong>IPO GMP Reality Checker</strong> · Built with Streamlit, Plotly &amp; pandas</span>
            <span>Master data: <code>data/ipo_master.csv</code> · Legacy read-only: <code>data/ipo_data.csv</code> · Not investment advice</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
