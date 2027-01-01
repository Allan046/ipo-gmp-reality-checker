"""IPO GMP Reality Checker — Interactive FinTech Analytics Dashboard.

Built on top of the existing ``src/calculations.py`` validation & calculation
pipeline and ``data/ipo_data.csv`` dataset without modifying existing files.
"""

from __future__ import annotations

import html
from pathlib import Path

import pandas as pd
import streamlit as st

from src.calculations import load_data
from src.dashboard_utils import (
    build_comparison_table,
    build_error_chart,
    build_gain_comparison_chart,
    build_price_comparison_chart,
    build_subscription_scatter,
    compute_kpis,
    enrich_for_display,
)

DATA_PATH = Path(__file__).parent / "data" / "ipo_data.csv"

st.set_page_config(
    page_title="IPO GMP Reality Checker | FinTech Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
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

    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.5rem;
    }

    .main .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2.5rem;
        max-width: 1440px;
    }

    /* Hide default Streamlit chrome clutter while keeping sidebar toggle */
    header[data-testid="stHeader"] {
        background: rgba(11, 18, 32, 0.72);
        backdrop-filter: blur(8px);
    }
    footer { visibility: hidden; }

    /* Hero header */
    .hero-card {
        background: linear-gradient(135deg, rgba(20, 36, 62, 0.96) 0%, rgba(13, 24, 44, 0.96) 100%);
        border: 1px solid #243B5C;
        border-radius: 14px;
        padding: 1.45rem 1.75rem;
        margin-bottom: 1.25rem;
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
        margin-bottom: 0.35rem;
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
        font-size: 0.93rem;
        color: #94A3B8;
        margin: 0.35rem 0 0 0;
        max-width: 680px;
    }
    .hero-badges {
        display: flex;
        gap: 0.55rem;
        flex-wrap: wrap;
        align-items: center;
    }

    /* Status pill badges */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.34rem 0.75rem;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.04em;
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
    .pill-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        display: inline-block;
    }
    .pill-real .pill-dot { background: #10B981; }
    .pill-synth .pill-dot { background: #F59E0B; }

    /* Warning banner when synthetic data is active */
    .synth-banner {
        background: rgba(245, 158, 11, 0.10);
        border: 1px solid rgba(245, 158, 11, 0.42);
        border-left: 4px solid #F59E0B;
        border-radius: 10px;
        padding: 0.75rem 1rem;
        margin-bottom: 1.15rem;
        font-size: 0.88rem;
        color: #FDE68A;
        line-height: 1.45;
    }
    .synth-banner strong { color: #FBBF24; }

    /* KPI card grid */
    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        gap: 1rem;
        margin-bottom: 1.15rem;
    }
    .kpi-card {
        background: linear-gradient(180deg, #13223B 0%, #0F1C31 100%);
        border: 1px solid #223858;
        border-radius: 12px;
        padding: 1.15rem 1.25rem;
        position: relative;
        overflow: hidden;
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        border-color: #38BDF8;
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
        margin-bottom: 0.45rem;
    }
    .kpi-value {
        font-size: 1.95rem;
        font-weight: 800;
        color: #F8FAFC;
        letter-spacing: -0.02em;
        line-height: 1.1;
        font-variant-numeric: tabular-nums;
    }
    .kpi-sub {
        font-size: 0.80rem;
        color: #94A3B8;
        margin-top: 0.5rem;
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
        margin-bottom: 1.25rem;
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
        color: #64748B;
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
        margin: 1.3rem 0 0.25rem 0;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .section-subtitle {
        font-size: 0.84rem;
        color: #94A3B8;
        margin: 0 0 0.8rem 0;
    }

    /* Panel wrapper look for methodology cards */
    .method-card {
        background: #101C32;
        border: 1px solid #223858;
        border-radius: 12px;
        padding: 1.15rem 1.25rem;
        height: 100%;
    }
    .method-card h4 {
        font-size: 0.94rem;
        font-weight: 700;
        color: #38BDF8;
        margin: 0 0 0.65rem 0;
        letter-spacing: 0.01em;
    }
    .formula-box {
        background: #0A1324;
        border: 1px solid #1D314F;
        border-left: 3px solid #38BDF8;
        border-radius: 8px;
        padding: 0.58rem 0.82rem;
        margin-bottom: 0.55rem;
        font-family: "JetBrains Mono", "Cascadia Code", Consolas, monospace;
        font-size: 0.80rem;
        color: #E2E8F0;
        line-height: 1.45;
    }
    .formula-box span.fname {
        color: #38BDF8;
        font-weight: 600;
    }
    .method-note {
        font-size: 0.83rem;
        color: #CBD5E1;
        line-height: 1.5;
        margin: 0.45rem 0 0 0;
    }

    /* Sidebar metadata box */
    .sidebar-box {
        background: #111E36;
        border: 1px solid #213756;
        border-radius: 10px;
        padding: 0.85rem 0.95rem;
        margin-top: 0.8rem;
        font-size: 0.80rem;
        color: #CBD5E1;
        line-height: 1.5;
    }
    .sidebar-box strong { color: #F8FAFC; }

    /* Tabs styling */
    button[data-baseweb="tab"] {
        background-color: transparent !important;
        color: #94A3B8 !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        padding: 0.55rem 1rem !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #38BDF8 !important;
        border-bottom-color: #38BDF8 !important;
    }

    /* Footer disclaimer */
    .app-footer {
        margin-top: 2rem;
        padding-top: 1rem;
        border-top: 1px solid #1E3250;
        font-size: 0.78rem;
        color: #64748B;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }

    /* Responsive breakpoints */
    @media (max-width: 1100px) {
        .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
        .insight-grid { grid-template-columns: 1fr; }
    }
    @media (max-width: 640px) {
        .kpi-grid { grid-template-columns: 1fr; }
        .hero-title { font-size: 1.45rem; }
        .hero-card { padding: 1.15rem; }
    }
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def get_ipo_dataset(path_str: str, mtime: float) -> pd.DataFrame:
    """Load & validate IPO CSV via existing src.calculations.load_data.

    ``mtime`` invalidates the cache automatically whenever ``ipo_data.csv`` is edited.
    """
    _ = mtime
    return load_data(Path(path_str))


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
    """Render the four primary KPI cards in a responsive CSS grid."""
    gain_class = "kpi-pos" if kpis["avg_actual_gain_pct"] >= 0 else "kpi-neg"
    bias_class = "kpi-pos" if kpis["bias_pp"] >= 0 else "kpi-neg"
    bias_note = "GMP underestimated listings" if kpis["bias_pp"] >= 0 else "GMP overestimated listings"

    if kpis["directional_accuracy_pct"] >= 70:
        acc_color = "#10B981"
        acc_text_cls = "kpi-pos"
    elif kpis["directional_accuracy_pct"] >= 50:
        acc_color = "#F59E0B"
        acc_text_cls = "kpi-amber"
    else:
        acc_color = "#F43F5E"
        acc_text_cls = "kpi-neg"

    scope_sub = (
        f"<span class='kpi-pos'>{kpis['real_count']} REAL</span>"
        f" · <span class='kpi-amber'>{kpis['synthetic_count']} SYNTHETIC</span>"
    )

    cards_html = f"""
    <div class="kpi-grid">
        <div class="kpi-card">
            <div class="kpi-accent" style="background: linear-gradient(90deg, #38BDF8, #0EA5E9);"></div>
            <div class="kpi-label">Total IPOs Analysed</div>
            <div class="kpi-value">{kpis['total_ipos']}</div>
            <div class="kpi-sub">{scope_sub}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-accent" style="background: linear-gradient(90deg, #38BDF8, #6366F1);"></div>
            <div class="kpi-label">Average GMP</div>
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
    """Render concise analytical takeaways computed strictly from filtered data."""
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


def main() -> None:
    try:
        file_mtime = DATA_PATH.stat().st_mtime
        full_df = get_ipo_dataset(str(DATA_PATH), file_mtime)
    except (FileNotFoundError, ValueError) as exc:
        st.error(f"Could not load IPO dataset from `{DATA_PATH.name}`:\n\n{exc}")
        st.stop()

    # ── Sidebar Filters ────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown(
            "<div style='font-size:0.72rem;font-weight:700;letter-spacing:0.12em;"
            "text-transform:uppercase;color:#38BDF8;'>Analytics Controls</div>"
            "<div style='font-size:1.15rem;font-weight:800;color:#F8FAFC;margin-bottom:0.8rem;'>"
            "Filter Portfolio View</div>",
            unsafe_allow_html=True,
        )

        status_option = st.radio(
            "Data Integrity Scope",
            options=["All (REAL + SYNTHETIC)", "REAL IPOs Only", "SYNTHETIC Demo Only"],
            index=0,
            help=(
                "Separate verified market records (REAL) from practice records "
                "(SYNTHETIC) before reading KPIs."
            ),
        )

        if status_option == "REAL IPOs Only":
            scoped_df = full_df[full_df["data_status"] == "REAL"].copy()
        elif status_option == "SYNTHETIC Demo Only":
            scoped_df = full_df[full_df["data_status"] == "SYNTHETIC"].copy()
        else:
            scoped_df = full_df.copy()

        available_ipos = scoped_df["ipo_name"].tolist()
        selected_ipos = st.multiselect(
            "Select Individual IPOs",
            options=available_ipos,
            default=available_ipos,
            help="Choose one or more IPOs to compare across KPIs, charts, and tables.",
        )

        filtered_df = scoped_df[scoped_df["ipo_name"].isin(selected_ipos)].copy()

        total_real = int((full_df["data_status"] == "REAL").sum())
        total_synth = int((full_df["data_status"] == "SYNTHETIC").sum())
        min_date = full_df["listing_date"].min().strftime("%d %b %Y")
        max_date = full_df["listing_date"].max().strftime("%d %b %Y")

        st.markdown(
            f"""
            <div class="sidebar-box">
                <strong>Dataset Snapshot</strong><br>
                File: <code>data/ipo_data.csv</code><br>
                Total Records: <strong>{len(full_df)}</strong>
                (<span style="color:#34D399;">{total_real} REAL</span>,
                 <span style="color:#FBBF24;">{total_synth} SYNTHETIC</span>)<br>
                Date Range: {min_date} – {max_date}<br>
                Active Selection: <strong>{len(filtered_df)}</strong> of {len(full_df)}
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="sidebar-box">
                <strong>Data Status Legend</strong><br>
                <span style="color:#34D399;">● REAL</span> — Market IPO record sourced from
                public reports listed in the Audit Trail.<br>
                <span style="color:#FBBF24;">● SYNTHETIC</span> — Fictional practice record
                marked <code>[DEMO]</code> in charts.
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Hero Header ────────────────────────────────────────────────────────────
    kpis = compute_kpis(filtered_df)
    badges_html = ""
    if kpis["real_count"] > 0:
        badges_html += (
            f"<span class='pill pill-real'><span class='pill-dot'></span>"
            f"{kpis['real_count']} REAL</span>"
        )
    if kpis["synthetic_count"] > 0:
        badges_html += (
            f"<span class='pill pill-synth'><span class='pill-dot'></span>"
            f"{kpis['synthetic_count']} SYNTHETIC DEMO</span>"
        )
    if not badges_html:
        badges_html = "<span class='pill pill-synth'>0 SELECTED</span>"

    st.markdown(
        f"""
        <div class="hero-card">
            <div>
                <div class="hero-eyebrow">Indian Primary Markets · Empirical Evaluation</div>
                <h1 class="hero-title">IPO GMP Reality Checker</h1>
                <p class="hero-subtitle">
                    Evaluating unofficial Grey Market Premium (GMP) expectations against actual
                    exchange listing prices, gain percentages, and prediction errors.
                </p>
            </div>
            <div class="hero-badges">{badges_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if filtered_df.empty:
        st.info(
            "No IPOs match your current filter selection. Choose at least one IPO in the "
            "left sidebar to display KPIs, charts, and comparisons."
        )
        st.stop()

    # Clear data-integrity alert whenever synthetic demo rows enter KPIs/charts
    if kpis["synthetic_count"] > 0:
        st.markdown(
            f"""
            <div class="synth-banner">
                <strong>Data Integrity Notice:</strong> Your active view includes
                <strong>{kpis['synthetic_count']} SYNTHETIC demo record(s)</strong> (marked in
                <span style="color:#FBBF24;font-weight:700;">amber / [DEMO]</span>). For real
                market conclusions, switch <strong>Data Integrity Scope</strong> in the sidebar to
                <strong>REAL IPOs Only</strong>.
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── KPI Cards & Executive Insight Strip ────────────────────────────────────
    render_kpi_cards(kpis)
    render_insight_strip(filtered_df, kpis)

    # ── Interactive Charts ─────────────────────────────────────────────────────
    st.markdown(
        "<div class='section-title'>Performance &amp; Error Analytics</div>"
        "<div class='section-subtitle'>Hover over any bar or marker for exact ₹ prices, percentage gains, and data-status details.</div>",
        unsafe_allow_html=True,
    )

    tab_gains, tab_context = st.tabs(
        ["Estimated vs Actual Gains", "Price Levels & Subscription Context"]
    )

    with tab_gains:
        col_left, col_right = st.columns([1.22, 1.0], gap="large")
        with col_left:
            st.markdown("**Estimated vs Actual Listing Gain (%)**")
            st.caption("Sky cyan = GMP-implied gain · Emerald = Actual listing gain · Amber hatched = SYNTHETIC demo")
            st.plotly_chart(
                build_gain_comparison_chart(filtered_df),
                width="stretch",
                config={"displayModeBar": False},
            )
        with col_right:
            st.markdown("**Prediction Error (Actual − Estimated, pp)**")
            st.caption("Positive (green) = listed above GMP estimate · Negative (rose) = listed below GMP estimate")
            st.plotly_chart(
                build_error_chart(filtered_df),
                width="stretch",
                config={"displayModeBar": False},
            )

    with tab_context:
        col_price, col_sub = st.columns([1.15, 1.0], gap="large")
        with col_price:
            hdr_c1, hdr_c2 = st.columns([2.2, 1.0])
            with hdr_c1:
                st.markdown("**Issue → Estimated → Actual Price (₹)**")
            with hdr_c2:
                use_log = st.checkbox("Log scale", value=True, help="Helps compare low-priced and high-priced IPOs side by side.")
            st.caption("Toggle log scale to compare ₹70 issues alongside ₹1,960 issues clearly.")
            st.plotly_chart(
                build_price_comparison_chart(filtered_df, log_scale=use_log),
                width="stretch",
                config={"displayModeBar": False},
            )
        with col_sub:
            st.markdown("**Subscription Multiple vs Actual Listing Gain**")
            st.caption("Explores whether higher investor demand aligns with stronger listing gains (small sample).")
            st.plotly_chart(
                build_subscription_scatter(filtered_df),
                width="stretch",
                config={"displayModeBar": False},
            )

    # ── IPO Comparison Table ───────────────────────────────────────────────────
    tbl_hdr_left, tbl_hdr_right = st.columns([3, 1])
    with tbl_hdr_left:
        st.markdown(
            "<div class='section-title'>IPO Comparison Table</div>"
            "<div class='section-subtitle'>Full side-by-side breakdown computed by <code>src/calculations.py</code>.</div>",
            unsafe_allow_html=True,
        )
    with tbl_hdr_right:
        table_df = build_comparison_table(filtered_df)
        csv_bytes = table_df.to_csv(index=False).encode("utf-8")
        st.write("")
        st.download_button(
            label="Download Filtered CSV",
            data=csv_bytes,
            file_name="ipo_gmp_comparison.csv",
            mime="text/csv",
            width="stretch",
        )

    st.dataframe(
        style_comparison_table(table_df),
        width="stretch",
        hide_index=True,
        column_config={
            "Issue Price (₹)": st.column_config.NumberColumn(format="₹%.2f"),
            "GMP (₹)": st.column_config.NumberColumn(format="₹%.2f"),
            "Estimated Listing (₹)": st.column_config.NumberColumn(format="₹%.2f"),
            "Actual Listing (₹)": st.column_config.NumberColumn(format="₹%.2f"),
            "Estimated Gain (%)": st.column_config.NumberColumn(format="%+.2f%%"),
            "Actual Gain (%)": st.column_config.NumberColumn(format="%+.2f%%"),
            "Prediction Error (pp)": st.column_config.NumberColumn(format="%+.2f pp"),
        },
    )

    # ── Methodology Section ────────────────────────────────────────────────────
    st.markdown(
        "<div class='section-title'>How GMP Predictions Are Calculated</div>"
        "<div class='section-subtitle'>Transparent formulas and FinTech evaluation metrics behind this dashboard.</div>",
        unsafe_allow_html=True,
    )

    m_col1, m_col2 = st.columns(2, gap="large")
    with m_col1:
        st.markdown(
            """
            <div class="method-card">
                <h4>1. Core Pricing &amp; Return Formulas (from src/calculations.py)</h4>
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
                    <strong>How to read Prediction Error:</strong> Measured in <em>percentage points (pp)</em>.
                    A <strong>positive</strong> error means the stock listed <em>above</em> the GMP estimate
                    (GMP was conservative). A <strong>negative</strong> error means it listed <em>below</em>
                    the GMP estimate (GMP was overly optimistic).
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with m_col2:
        st.markdown(
            f"""
            <div class="method-card">
                <h4>2. Accuracy Metrics &amp; Analytical Caveats</h4>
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
                    <strong>Important caveat:</strong> GMP is an <em>unofficial, unregulated over-the-counter quote</em>
                    that can differ across websites and shift rapidly before listing day. Even across
                    <strong>{total_real} REAL IPOs</strong> in this dataset, treat results as empirical portfolio
                    analysis—not guaranteed forecasts or investment advice.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ── Source Notes & Audit Trail ─────────────────────────────────────────────
    with st.expander("Source Notes & Data Audit Trail (listing dates, subscription & URLs)", expanded=False):
        audit_cols = {
            "IPO Name": filtered_df["ipo_name"],
            "Company": filtered_df["company_name"],
            "Listing Date": filtered_df["listing_date"].dt.strftime("%Y-%m-%d"),
            "Subscription (×)": filtered_df["subscription_times"].astype(float),
            "Status": filtered_df["data_status"],
        }
        if "gmp_observation_date" in filtered_df.columns:
            audit_cols["GMP Obs. Date"] = filtered_df["gmp_observation_date"].fillna("UNAVAILABLE")
        if "gmp_date_precision" in filtered_df.columns:
            audit_cols["Date Precision"] = filtered_df["gmp_date_precision"].fillna("")
        if "verification_status" in filtered_df.columns:
            audit_cols["Verification"] = filtered_df["verification_status"].fillna("")
        if "source_domain" in filtered_df.columns:
            audit_cols["Source Domain(s)"] = filtered_df["source_domain"].fillna("")
        audit_cols["Source URL"] = filtered_df["source_url"].fillna("")
        audit_cols["Notes"] = filtered_df["notes"].fillna("")
        audit_df = pd.DataFrame(audit_cols)
        st.dataframe(
            audit_df,
            width="stretch",
            hide_index=True,
            column_config={
                "Subscription (×)": st.column_config.NumberColumn(format="%.2f×"),
                "Source URL": st.column_config.LinkColumn("Source URL", display_text="Open source"),
            },
        )

    # ── Footer ─────────────────────────────────────────────────────────────────
    st.markdown(
        """
        <div class="app-footer">
            <span><strong>IPO GMP Reality Checker</strong> · Built with Streamlit, Plotly &amp; pandas</span>
            <span>Single source of truth: <code>data/ipo_data.csv</code> &amp; <code>src/calculations.py</code> · Educational portfolio demo, not investment advice</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
