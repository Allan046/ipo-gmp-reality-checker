"""Helper metrics, formatting, and Plotly charts for the Streamlit dashboard.

All core IPO loading, validation, and listing-gain calculations are delegated to
``src.calculations.load_data`` so the CLI app and web dashboard share one source
of truth.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

# Institutional navy-blue FinTech palette
NAVY_BG = "#0B1220"
NAVY_CARD = "#111D33"
NAVY_SURFACE = "#162642"
NAVY_BORDER = "#243B5C"
TEXT_PRIMARY = "#E8EEF7"
TEXT_MUTED = "#94A3B8"
ACCENT_EST = "#38BDF8"      # Sky cyan for Estimated / GMP
ACCENT_ACTUAL = "#10B981"   # Emerald for Actual / outperformance / REAL
ACCENT_NEG = "#F43F5E"      # Rose for negative error / miss
ACCENT_WARN = "#F59E0B"     # Amber for SYNTHETIC demo data
ACCENT_ISSUE = "#94A3B8"    # Slate for Issue Price baseline


def _short_ipo_name(name: str) -> str:
    """Trim redundant trailing ' IPO' for compact chart labels."""
    text = str(name).strip()
    return text[:-4].strip() if text.upper().endswith(" IPO") else text


def _sign_bucket(value: float) -> int:
    """Classify gain direction (+1 positive, -1 negative, 0 flat)."""
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


def enrich_for_display(df: pd.DataFrame) -> pd.DataFrame:
    """Add presentation-only columns without modifying source calculation columns."""
    out = df.copy()
    out["short_name"] = out["ipo_name"].map(_short_ipo_name)
    out["chart_label"] = out.apply(
        lambda r: f"{r['short_name']} [DEMO]" if r["data_status"] == "SYNTHETIC" else r["short_name"],
        axis=1,
    )
    out["direction_hit"] = [
        _sign_bucket(e) == _sign_bucket(a)
        for e, a in zip(out["estimated_gain_pct"], out["actual_gain_pct"])
    ]
    out["direction_status"] = np.where(out["direction_hit"], "Hit", "Miss")
    out["abs_error_pp"] = out["error_pct_points"].abs()
    return out


def compute_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute portfolio-level KPI summary metrics for the filtered IPO selection."""
    if df.empty:
        return {
            "total_ipos": 0,
            "real_count": 0,
            "synthetic_count": 0,
            "avg_gmp": 0.0,
            "avg_est_gain_pct": 0.0,
            "avg_actual_gain_pct": 0.0,
            "mae_pp": 0.0,
            "rmse_pp": 0.0,
            "bias_pp": 0.0,
            "directional_hits": 0,
            "directional_accuracy_pct": 0.0,
        }

    work = enrich_for_display(df) if "direction_hit" not in df.columns else df
    total = int(len(work))
    real_count = int((work["data_status"] == "REAL").sum())
    synthetic_count = int((work["data_status"] == "SYNTHETIC").sum())
    errors = work["error_pct_points"].astype(float)
    hits = int(work["direction_hit"].sum())

    return {
        "total_ipos": total,
        "real_count": real_count,
        "synthetic_count": synthetic_count,
        "avg_gmp": float(work["gmp"].astype(float).mean()),
        "avg_est_gain_pct": float(work["estimated_gain_pct"].astype(float).mean()),
        "avg_actual_gain_pct": float(work["actual_gain_pct"].astype(float).mean()),
        "mae_pp": float(errors.abs().mean()),
        "rmse_pp": float(np.sqrt((errors**2).mean())),
        "bias_pp": float(errors.mean()),
        "directional_hits": hits,
        "directional_accuracy_pct": float(hits / total * 100.0),
    }


def _apply_navy_layout(fig: go.Figure, height: int = 390, y_title: str = "", x_title: str = "") -> go.Figure:
    """Apply consistent institutional navy-blue styling to a Plotly figure."""
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(17,29,51,0.55)",
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", color=TEXT_PRIMARY, size=12),
        margin=dict(l=52, r=24, t=54, b=52),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(0,0,0,0)",
            font=dict(color=TEXT_PRIMARY, size=12),
        ),
        hoverlabel=dict(
            bgcolor="#0F1A2E",
            bordercolor=NAVY_BORDER,
            font=dict(color=TEXT_PRIMARY, size=12, family="Inter, Segoe UI, system-ui, sans-serif"),
        ),
        xaxis=dict(
            title=dict(text=x_title, font=dict(color=TEXT_MUTED, size=12)),
            gridcolor="rgba(148,163,184,0.12)",
            linecolor=NAVY_BORDER,
            tickfont=dict(color=TEXT_PRIMARY, size=12),
            zeroline=False,
        ),
        yaxis=dict(
            title=dict(text=y_title, font=dict(color=TEXT_MUTED, size=12)),
            gridcolor="rgba(148,163,184,0.14)",
            linecolor=NAVY_BORDER,
            tickfont=dict(color=TEXT_MUTED, size=11),
            zeroline=True,
            zerolinecolor="rgba(226,232,240,0.35)",
            zerolinewidth=1.2,
        ),
    )
    return fig


def build_gain_comparison_chart(df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing Estimated vs Actual Listing Gain (%)."""
    work = enrich_for_display(df).sort_values("actual_gain_pct", ascending=False)
    labels = work["chart_label"].tolist()
    is_synth = work["data_status"] == "SYNTHETIC"

    est_colors = [
        "rgba(245, 158, 11, 0.55)" if s else ACCENT_EST for s in is_synth
    ]
    act_colors = [
        "rgba(245, 158, 11, 0.95)" if s else ACCENT_ACTUAL for s in is_synth
    ]
    act_line_colors = [
        "#FDE68A" if s else "#34D399" for s in is_synth
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Estimated Gain % (GMP)",
            x=labels,
            y=work["estimated_gain_pct"],
            marker=dict(
                color=est_colors,
                line=dict(color=["#FCD34D" if s else ACCENT_EST for s in is_synth], width=1.2),
                pattern=dict(shape=["/" if s else "" for s in is_synth], fgcolor="rgba(11,18,32,0.55)"),
            ),
            text=[f"{v:+.1f}%" for v in work["estimated_gain_pct"]],
            textposition="outside",
            textfont=dict(color=TEXT_PRIMARY, size=11),
            cliponaxis=False,
            customdata=np.stack(
                [work["ipo_name"], work["issue_price"], work["gmp"], work["estimated_listing_price"], work["data_status"]],
                axis=-1,
            ),
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[4]})<br>"
                "Issue Price: ₹%{customdata[1]:,.2f}<br>"
                "GMP: ₹%{customdata[2]:,.2f}<br>"
                "Estimated Listing: ₹%{customdata[3]:,.2f}<br>"
                "<b>Estimated Gain: %{y:+.2f}%</b><extra></extra>"
            ),
        )
    )
    fig.add_trace(
        go.Bar(
            name="Actual Listing Gain %",
            x=labels,
            y=work["actual_gain_pct"],
            marker=dict(
                color=act_colors,
                line=dict(color=act_line_colors, width=1.2),
            ),
            text=[f"{v:+.1f}%" for v in work["actual_gain_pct"]],
            textposition="outside",
            textfont=dict(color=TEXT_PRIMARY, size=11),
            cliponaxis=False,
            customdata=np.stack(
                [work["ipo_name"], work["issue_price"], work["actual_listing_price"], work["error_pct_points"], work["data_status"]],
                axis=-1,
            ),
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[4]})<br>"
                "Issue Price: ₹%{customdata[1]:,.2f}<br>"
                "Actual Listing: ₹%{customdata[2]:,.2f}<br>"
                "<b>Actual Gain: %{y:+.2f}%</b><br>"
                "Prediction Error: %{customdata[3]:+.2f} pp<extra></extra>"
            ),
        )
    )

    y_min = min(float(work[["estimated_gain_pct", "actual_gain_pct"]].min().min()), 0.0)
    y_max = max(float(work[["estimated_gain_pct", "actual_gain_pct"]].max().max()), 10.0)
    pad = max((y_max - y_min) * 0.2, 8.0)

    fig = _apply_navy_layout(fig, height=400, y_title="Listing Gain (%)")
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.10)
    fig.update_yaxes(range=[y_min - (pad if y_min < 0 else 4), y_max + pad])
    return fig


def build_error_chart(df: pd.DataFrame) -> go.Figure:
    """Horizontal diverging bar chart showing Prediction Error (Actual - Estimated, pp)."""
    work = enrich_for_display(df).sort_values("error_pct_points", ascending=True)
    bar_colors = []
    line_colors = []
    for _, row in work.iterrows():
        if row["data_status"] == "SYNTHETIC":
            bar_colors.append("rgba(245, 158, 11, 0.78)")
            line_colors.append("#FCD34D")
        elif row["error_pct_points"] >= 0:
            bar_colors.append(ACCENT_ACTUAL)
            line_colors.append("#34D399")
        else:
            bar_colors.append(ACCENT_NEG)
            line_colors.append("#FB7185")

    fig = go.Figure(
        go.Bar(
            y=work["chart_label"],
            x=work["error_pct_points"],
            orientation="h",
            marker=dict(
                color=bar_colors,
                line=dict(color=line_colors, width=1.2),
            ),
            text=[f"{v:+.2f} pp" for v in work["error_pct_points"]],
            textposition="outside",
            textfont=dict(color=TEXT_PRIMARY, size=11),
            cliponaxis=False,
            customdata=np.stack(
                [work["ipo_name"], work["estimated_gain_pct"], work["actual_gain_pct"], work["data_status"], work["direction_status"]],
                axis=-1,
            ),
            hovertemplate=(
                "<b>%{customdata[0]}</b> (%{customdata[3]})<br>"
                "Estimated Gain: %{customdata[1]:+.2f}%<br>"
                "Actual Gain: %{customdata[2]:+.2f}%<br>"
                "<b>Error (Actual − Est): %{x:+.2f} pp</b><br>"
                "Direction Call: %{customdata[4]}<extra></extra>"
            ),
        )
    )

    x_min = min(float(work["error_pct_points"].min()), 0.0)
    x_max = max(float(work["error_pct_points"].max()), 0.0)
    pad = max((x_max - x_min) * 0.3, 4.0)

    fig = _apply_navy_layout(fig, height=400, x_title="Error (Percentage Points = Actual % − Estimated %)")
    fig.update_layout(
        margin=dict(l=120, r=42, t=54, b=52),
        showlegend=False,
        yaxis=dict(
            gridcolor="rgba(0,0,0,0)",
            linecolor=NAVY_BORDER,
            tickfont=dict(color=TEXT_PRIMARY, size=12),
        ),
        xaxis=dict(
            range=[x_min - pad, x_max + pad],
            gridcolor="rgba(148,163,184,0.14)",
            zeroline=True,
            zerolinecolor="rgba(226,232,240,0.45)",
            zerolinewidth=1.4,
        ),
    )
    return fig


def build_price_comparison_chart(df: pd.DataFrame, log_scale: bool = False) -> go.Figure:
    """Dumbbell-style chart showing Issue, Estimated, and Actual listing price (₹)."""
    work = enrich_for_display(df).sort_values("issue_price", ascending=True)
    fig = go.Figure()

    # Connecting range line between min and max price per IPO
    for _, row in work.iterrows():
        lo = min(row["issue_price"], row["estimated_listing_price"], row["actual_listing_price"])
        hi = max(row["issue_price"], row["estimated_listing_price"], row["actual_listing_price"])
        fig.add_trace(
            go.Scatter(
                x=[lo, hi],
                y=[row["chart_label"], row["chart_label"]],
                mode="lines",
                line=dict(color="rgba(148,163,184,0.45)", width=2.5),
                showlegend=False,
                hoverinfo="skip",
            )
        )

    fig.add_trace(
        go.Scatter(
            name="Issue Price (₹)",
            x=work["issue_price"],
            y=work["chart_label"],
            mode="markers",
            marker=dict(color=ACCENT_ISSUE, size=11, symbol="diamond", line=dict(color=TEXT_PRIMARY, width=1)),
            hovertemplate="<b>%{y}</b><br>Issue Price: ₹%{x:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Estimated Listing Price (₹)",
            x=work["estimated_listing_price"],
            y=work["chart_label"],
            mode="markers",
            marker=dict(color=ACCENT_EST, size=12, symbol="circle", line=dict(color="#E0F2FE", width=1.2)),
            hovertemplate="<b>%{y}</b><br>Estimated Listing: ₹%{x:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            name="Actual Listing Price (₹)",
            x=work["actual_listing_price"],
            y=work["chart_label"],
            mode="markers",
            marker=dict(
                color=[ACCENT_WARN if s == "SYNTHETIC" else ACCENT_ACTUAL for s in work["data_status"]],
                size=13,
                symbol="circle",
                line=dict(color="#FFFFFF", width=1.2),
            ),
            hovertemplate="<b>%{y}</b><br>Actual Listing: ₹%{x:,.2f}<extra></extra>",
        )
    )

    fig = _apply_navy_layout(fig, height=340, x_title="Price per Share (₹)")
    fig.update_layout(margin=dict(l=120, r=28, t=54, b=52))
    fig.update_xaxes(type="log" if log_scale else "linear", gridcolor="rgba(148,163,184,0.14)")
    fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
    return fig


def build_subscription_scatter(df: pd.DataFrame) -> go.Figure:
    """Scatter plot of Subscription Multiple (x) vs Actual Listing Gain (%)."""
    work = enrich_for_display(df)
    fig = go.Figure()

    for status, color, symbol, label in [
        ("REAL", ACCENT_ACTUAL, "circle", "REAL IPO Data"),
        ("SYNTHETIC", ACCENT_WARN, "diamond", "SYNTHETIC Demo Data"),
    ]:
        sub = work[work["data_status"] == status]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                name=label,
                x=sub["subscription_times"],
                y=sub["actual_gain_pct"],
                mode="markers+text",
                text=sub["short_name"],
                textposition="top center",
                textfont=dict(color=TEXT_PRIMARY, size=11),
                marker=dict(
                    size=14,
                    color=color,
                    symbol=symbol,
                    line=dict(color="#FFFFFF", width=1.2),
                ),
                customdata=np.stack(
                    [sub["ipo_name"], sub["estimated_gain_pct"], sub["error_pct_points"]],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{customdata[0]}</b> (" + status + ")<br>"
                    "Subscription: %{x:.2f}×<br>"
                    "Actual Gain: %{y:+.2f}%<br>"
                    "Estimated Gain (GMP): %{customdata[1]:+.2f}%<br>"
                    "Error: %{customdata[2]:+.2f} pp<extra></extra>"
                ),
            )
        )

    fig = _apply_navy_layout(
        fig,
        height=340,
        x_title="Subscription Multiple (×)",
        y_title="Actual Listing Gain (%)",
    )
    fig.update_xaxes(rangemode="tozero")
    return fig


def build_comparison_table(df: pd.DataFrame) -> pd.DataFrame:
    """Build the formatted IPO comparison DataFrame with requested columns."""
    work = enrich_for_display(df)
    return pd.DataFrame(
        {
            "IPO Name": work["ipo_name"],
            "Data Status": work["data_status"],
            "Issue Price (₹)": work["issue_price"].astype(float),
            "GMP (₹)": work["gmp"].astype(float),
            "Estimated Listing (₹)": work["estimated_listing_price"].astype(float),
            "Actual Listing (₹)": work["actual_listing_price"].astype(float),
            "Estimated Gain (%)": work["estimated_gain_pct"].astype(float),
            "Actual Gain (%)": work["actual_gain_pct"].astype(float),
            "Prediction Error (pp)": work["error_pct_points"].astype(float),
            "Direction": work["direction_status"],
        }
    )


# ── Phase 2: Master Lifecycle Directory, IST Status & Null-Safe Helpers ────────

DASHBOARD_SECTIONS: tuple[str, ...] = (
    "All IPOs (2020+)",
    "Mainboard IPOs",
    "SME IPOs",
    "Open IPOs",
    "Upcoming IPOs",
    "IPO Pipeline / DRHP",
    "Historical IPOs",
    "Postponed / Withdrawn",
)

UPCOMING_SECTION_STATUSES: set[str] = {
    "Confirmed Upcoming",
    "Expected / Watchlist",
    "Upcoming",
    "Unverified",
}

PIPELINE_SECTION_STATUSES: set[str] = {
    "DRHP Filed",
    "SEBI Observations Received",
    "RHP Filed",
    "SEBI observations received",
    "DRHP filed, awaiting SEBI observations",
    "Awaiting exchange approval",
}

HISTORICAL_SECTION_STATUSES: set[str] = {
    "Listed",
    "Closed awaiting listing",
}

WITHDRAWN_SECTION_STATUSES: set[str] = {
    "Postponed / Withdrawn",
    "Withdrawn",
    "Cancelled",
    "Lapsed",
    "Rejected",
}

DATE_NOT_ANNOUNCED = "Date not announced"
GMP_NOT_AVAILABLE = "Not Available"


def format_gmp_display(
    gmp: object,
    gmp_status: object = None,
    *,
    is_synthetic: bool = False,
) -> str:
    """Format unofficial GMP cleanly; returns 'Not Available' when missing."""
    from src.schema import is_blank

    status_up = str(gmp_status or "").strip().upper()
    if is_blank(gmp) or status_up == "UNAVAILABLE":
        return GMP_NOT_AVAILABLE
    try:
        val = float(gmp)
    except (TypeError, ValueError):
        return GMP_NOT_AVAILABLE
    if not np.isfinite(val):
        return GMP_NOT_AVAILABLE
    if is_synthetic or status_up == "SYNTHETIC":
        return f"₹{val:,.2f} [DEMO]"
    return f"₹{val:,.2f} (unofficial)"


def format_year_label(issue_year: object, listing_year: object = None) -> str:
    """Return year string or 'Date not announced' when dates are unknown."""
    from src.schema import is_blank

    for candidate in (issue_year, listing_year):
        if not is_blank(candidate):
            try:
                return str(int(float(candidate)))
            except (TypeError, ValueError):
                continue
    return DATE_NOT_ANNOUNCED


def compute_ist_status_column(df: pd.DataFrame, now_ist=None) -> pd.Series:
    """Compute effective IST status for every row without mutating source files."""
    from src.schema import compute_ist_status

    if df.empty:
        return pd.Series([], index=df.index, dtype="object")
    return pd.Series(
        [
            compute_ist_status(
                row.get("opening_date"),
                row.get("closing_date"),
                row.get("listing_date"),
                current_status=row.get("status"),
                now_ist=now_ist,
            )
            for _, row in df.iterrows()
        ],
        index=df.index,
        dtype="object",
    )


def enrich_master_for_display(df: pd.DataFrame, now_ist=None) -> pd.DataFrame:
    """Add display-only columns (IST status, year label, GMP text) to master df."""
    out = df.copy()
    if out.empty:
        out["effective_status"] = pd.Series([], dtype="object")
        out["year_label"] = pd.Series([], dtype="object")
        out["gmp_display"] = pd.Series([], dtype="object")
        return out

    out["effective_status"] = compute_ist_status_column(out, now_ist=now_ist)
    out["year_label"] = [
        format_year_label(iy, ly)
        for iy, ly in zip(out["issue_year"], out["listing_year"])
    ]
    out["gmp_display"] = [
        format_gmp_display(g, gs, is_synthetic=bool(syn))
        for g, gs, syn in zip(out["gmp"], out["gmp_status"], out["is_synthetic"])
    ]
    return out


def apply_scope_filter(df: pd.DataFrame, scope: str) -> pd.DataFrame:
    """Apply Data Integrity Scope filter ('All', 'REAL only', 'SYNTHETIC only')."""
    if df.empty:
        return df.copy()
    if scope == "REAL IPOs Only":
        return df[df["data_status"] == "REAL"].copy()
    if scope == "SYNTHETIC Demo Only":
        return df[df["data_status"] == "SYNTHETIC"].copy()
    return df.copy()


def get_year_options(df: pd.DataFrame) -> list[str]:
    """Return sorted year filter choices (newest first) plus 'Date not announced'."""
    if df.empty:
        return []
    work = df if "year_label" in df.columns else enrich_master_for_display(df)
    numeric_years = sorted(
        {y for y in work["year_label"].astype(str) if y.isdigit()},
        reverse=True,
    )
    if (work["year_label"] == DATE_NOT_ANNOUNCED).any():
        numeric_years.append(DATE_NOT_ANNOUNCED)
    return numeric_years


def get_exchange_options(df: pd.DataFrame) -> list[str]:
    """Return distinct exchanges present in the master DataFrame."""
    if df.empty:
        return []
    ex_set: set[str] = set()
    for val in df["exchanges"].fillna(""):
        for part in str(val).split(";"):
            clean = part.strip().upper()
            if clean:
                ex_set.add(clean)
    return sorted(ex_set)


def filter_master_directory(
    df: pd.DataFrame,
    *,
    section: str = "All IPOs (2020+)",
    scope: str = "All (REAL + SYNTHETIC)",
    years: list[str] | None = None,
    categories: list[str] | None = None,
    exchanges: list[str] | None = None,
    statuses: list[str] | None = None,
    now_ist=None,
) -> pd.DataFrame:
    """Filter master IPO DataFrame by scope, section, year, category, exchange, status.

    Empty/None filter lists mean 'all'. Records without dates appear under
    ``'Date not announced'`` in the year filter.
    """
    work = df.copy() if "effective_status" in df.columns else enrich_master_for_display(df, now_ist=now_ist)
    work = apply_scope_filter(work, scope)
    if work.empty:
        return work

    if section == "All IPOs (2020+)":
        # Exclude pre-2020 lapsed watchlist filings (e.g., Bajaj Energy 2019) from 2020+ count
        work = work[~work["notes"].fillna("").str.contains("PRE_2020_LAPSED_FILING", case=False)]
    elif section == "Mainboard IPOs":
        work = work[work["category"] == "Mainboard"]
    elif section == "SME IPOs":
        work = work[work["category"] == "SME"]
    elif section == "Open IPOs":
        work = work[work["effective_status"] == "Open"]
    elif section == "Upcoming IPOs":
        work = work[work["effective_status"].isin(UPCOMING_SECTION_STATUSES)]
    elif section == "IPO Pipeline / DRHP":
        work = work[work["effective_status"].isin(PIPELINE_SECTION_STATUSES)]
    elif section == "Historical IPOs":
        work = work[work["effective_status"].isin(HISTORICAL_SECTION_STATUSES)]
    elif section == "Postponed / Withdrawn":
        work = work[work["effective_status"].isin(WITHDRAWN_SECTION_STATUSES)]

    if years:
        year_set = {str(y) for y in years}
        work = work[work["year_label"].astype(str).isin(year_set)]

    if categories:
        cat_set = {str(c) for c in categories}
        work = work[work["category"].astype(str).isin(cat_set)]

    if exchanges:
        ex_set = {str(e).strip().upper() for e in exchanges}
        work = work[
            work["exchanges"].fillna("").map(
                lambda s: any(p.strip().upper() in ex_set for p in str(s).split(";") if p.strip())
            )
        ]

    if statuses:
        st_set = {str(s) for s in statuses}
        work = work[work["effective_status"].astype(str).isin(st_set)]

    # Sort newest listing/opening date first, undated pipeline rows at the end
    sort_date = work["listing_date"].replace("", pd.NA).fillna(work["opening_date"].replace("", pd.NA))
    work = work.assign(_sort_dt=pd.to_datetime(sort_date, errors="coerce"))
    work = work.sort_values(["_sort_dt", "ipo_name"], ascending=[False, True], na_position="last")
    return work.drop(columns=["_sort_dt"]).reset_index(drop=True)


def master_to_gmp_analytics_df(df: pd.DataFrame) -> pd.DataFrame:
    """Adapt eligible master records to legacy schema and compute GMP metrics via src.calculations.

    Includes ONLY rows with numeric ``issue_price``, ``gmp``, and ``listing_price``
    plus a valid ``listing_date`` and ``status == 'Listed'`` so unavailable-GMP and
    pipeline/upcoming issues never pollute historical GMP accuracy math.
    """
    from src.calculations import add_calculations

    if df.empty:
        return pd.DataFrame()

    work = df.copy()
    status_col = work["effective_status"] if "effective_status" in work.columns else work["status"]
    issue_num = pd.to_numeric(work["issue_price"], errors="coerce")
    gmp_num = pd.to_numeric(work["gmp"], errors="coerce")
    list_num = pd.to_numeric(work["listing_price"], errors="coerce")
    sub_num = pd.to_numeric(work["subscription_times"], errors="coerce")
    list_dt = pd.to_datetime(work["listing_date"], format="%Y-%m-%d", errors="coerce")

    eligible = (
        (status_col.astype(str) == "Listed")
        & issue_num.notna()
        & (issue_num > 0)
        & gmp_num.notna()
        & list_num.notna()
        & (list_num > 0)
        & ((issue_num + gmp_num) > 0)
        & list_dt.notna()
    )
    if not eligible.any():
        return pd.DataFrame()

    sub = work[eligible].copy()
    adapted = pd.DataFrame(
        {
            "ipo_id": sub["ipo_id"].astype(str),
            "ipo_name": sub["ipo_name"].astype(str),
            "company_name": sub["company_name"].astype(str),
            "issue_price": issue_num[eligible].astype(float),
            "gmp": gmp_num[eligible].astype(float),
            "gmp_observation_date": sub["gmp_date"].replace("", "UNAVAILABLE").fillna("UNAVAILABLE"),
            "gmp_date_precision": sub["gmp_date_precision"].fillna(""),
            "actual_listing_price": list_num[eligible].astype(float),
            "listing_date": list_dt[eligible],
            "subscription_times": sub_num[eligible].astype(float),
            "data_status": sub["data_status"].astype(str),
            "audit_tier": sub["audit_tier"].fillna(""),
            "verification_status": sub["verification_status"].fillna(""),
            "source_url_type": sub["source_url_type"].fillna(""),
            "nse_open_check_status": sub["nse_open_check_status"].fillna(""),
            "gmp_conflict_flag": sub["gmp_conflict_flag"].fillna(""),
            "gmp_conflict_detail": sub["gmp_conflict_detail"].fillna(""),
            "source_domain": sub["source_domain"].fillna(""),
            "source_url": sub["source_url"].fillna(""),
            "notes": sub["notes"].fillna(""),
            "category": sub["category"].fillna(""),
            "exchanges": sub["exchanges"].fillna(""),
        }
    )
    return add_calculations(adapted).reset_index(drop=True)


def build_directory_table(df: pd.DataFrame, now_ist=None) -> pd.DataFrame:
    """Build the full master IPO directory table (including NULL GMP & pipeline)."""
    work = df if "effective_status" in df.columns else enrich_master_for_display(df, now_ist=now_ist)

    def _status_label(row: pd.Series) -> str:
        base = str(row["effective_status"])
        if bool(row.get("is_synthetic", False)) or str(row.get("data_status", "")) == "SYNTHETIC":
            return f"{base} [DEMO]"
        return base

    return pd.DataFrame(
        {
            "IPO ID": work["ipo_id"].astype(str),
            "IPO Name": work["ipo_name"].astype(str),
            "Company": work["company_name"].astype(str),
            "Year": work["year_label"].astype(str),
            "Category": work["category"].astype(str),
            "Exchange(s)": work["exchanges"].replace("", "—").fillna("—"),
            "Status": [_status_label(r) for _, r in work.iterrows()],
            "Date Confidence": work["date_confidence"].fillna("unknown").astype(str),
            "Opening Date": work["opening_date"].replace("", DATE_NOT_ANNOUNCED).fillna(DATE_NOT_ANNOUNCED),
            "Listing Date": work["listing_date"].replace("", DATE_NOT_ANNOUNCED).fillna(DATE_NOT_ANNOUNCED),
            "Issue Price (₹)": pd.to_numeric(work["issue_price"], errors="coerce"),
            "GMP (Unofficial)": work["gmp_display"].astype(str),
            "Listing Price (₹)": pd.to_numeric(work["listing_price"], errors="coerce"),
            "Listing Gain (%)": pd.to_numeric(work["listing_gain_pct"], errors="coerce"),
            "Subscription (×)": pd.to_numeric(work["subscription_times"], errors="coerce"),
            "Data Status": work["data_status"].astype(str),
            "Sources": work["source_count"].fillna(0).astype(int),
            "Last Verified": work["last_verified_date"].replace("", "—").fillna("—"),
            "Source URL": work["source_url"].fillna("").astype(str),
        }
    )


def count_sections(df: pd.DataFrame, now_ist=None) -> dict[str, int]:
    """Compute record counts for each dashboard section."""
    work = df if "effective_status" in df.columns else enrich_master_for_display(df, now_ist=now_ist)
    not_pre2020 = ~work["notes"].fillna("").str.contains("PRE_2020_LAPSED_FILING", case=False)
    return {
        "All IPOs (2020+)": int(not_pre2020.sum()),
        "Mainboard IPOs": int((work["category"] == "Mainboard").sum()),
        "SME IPOs": int((work["category"] == "SME").sum()),
        "Open IPOs": int((work["effective_status"] == "Open").sum()),
        "Upcoming IPOs": int(work["effective_status"].isin(UPCOMING_SECTION_STATUSES).sum()),
        "IPO Pipeline / DRHP": int(work["effective_status"].isin(PIPELINE_SECTION_STATUSES).sum()),
        "Historical IPOs": int(work["effective_status"].isin(HISTORICAL_SECTION_STATUSES).sum()),
        "Postponed / Withdrawn": int(work["effective_status"].isin(WITHDRAWN_SECTION_STATUSES).sum()),
    }
