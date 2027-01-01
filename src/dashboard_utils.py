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
