"""Pure, framework-independent global search module for IPO records.

Designed to work across ALL records in ``data/ipo_master.csv`` regardless of
active dashboard section or filters, with case-insensitive partial matching,
Indian corporate name variant tolerance (``Ltd``/``Limited``, ``&``/``and``,
parenthetical aliases like ``ixigo`` / ``FirstCry``), and unique ``ipo_id``
lookup for reliable mobile and desktop selection.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

from src.schema import is_blank

_VARIANT_REPLACEMENTS = {
    "limited": "ltd",
    "private": "pvt",
    "company": "co",
    "corporation": "corp",
    "international": "intl",
}


def normalize_query(text: str) -> str:
    """Normalize search text for case-insensitive, variant-tolerant matching."""
    value = str(text or "").lower().strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    tokens = [_VARIANT_REPLACEMENTS.get(tok, tok) for tok in value.split()]
    return " ".join(tokens)


def _format_year_label(row: pd.Series) -> str:
    issue_year = row.get("issue_year")
    if not is_blank(issue_year):
        try:
            return str(int(float(issue_year)))
        except (TypeError, ValueError):
            pass
    listing_year = row.get("listing_year")
    if not is_blank(listing_year):
        try:
            return str(int(float(listing_year)))
        except (TypeError, ValueError):
            pass
    return "Date not announced"


def _row_to_summary(row: pd.Series, score: int, match_reason: str) -> dict[str, Any]:
    return {
        "ipo_id": str(row["ipo_id"]),
        "ipo_name": str(row["ipo_name"]),
        "company_name": str(row["company_name"]),
        "year_label": _format_year_label(row),
        "category": str(row.get("category", "UNKNOWN")),
        "status": str(row.get("status", "")),
        "exchanges": str(row.get("exchanges", "")),
        "data_status": str(row.get("data_status", "REAL")),
        "is_synthetic": bool(row.get("is_synthetic", False)),
        "score": score,
        "match_reason": match_reason,
    }


def search_ipos(
    df: pd.DataFrame,
    query: str,
    *,
    limit: int = 25,
    include_synthetic: bool = True,
) -> list[dict[str, Any]]:
    """Search every record in ``df`` regardless of external section/filters.

    Returns a ranked list of match summaries keyed by unique ``ipo_id``.
    Returns ``[]`` for empty queries or when no records match.
    """
    norm_q = normalize_query(query)
    if not norm_q:
        return []

    compact_q = norm_q.replace(" ", "")
    q_tokens = norm_q.split()
    matches: list[dict[str, Any]] = []

    for _, row in df.iterrows():
        if not include_synthetic and bool(row.get("is_synthetic", False)):
            continue

        ipo_id_low = str(row.get("ipo_id", "")).lower()
        name_norm = normalize_query(str(row.get("ipo_name", "")))
        comp_norm = normalize_query(str(row.get("company_name", "")))
        alias_norm = normalize_query(str(row.get("aliases", "")).replace(";", " "))
        compact_name = name_norm.replace(" ", "")
        compact_comp = comp_norm.replace(" ", "")
        combined_text = " ".join(
            [
                name_norm,
                comp_norm,
                alias_norm,
                str(row.get("normalized_name", "")).lower(),
                str(row.get("exchanges", "")).lower().replace(";", " "),
                str(row.get("category", "")).lower(),
                str(row.get("status", "")).lower(),
                _format_year_label(row).lower(),
                ipo_id_low,
            ]
        )

        score = 0
        reason = ""
        if query.strip().lower() == ipo_id_low:
            score, reason = 100, "exact_id"
        elif norm_q == name_norm or norm_q == comp_norm:
            score, reason = 95, "exact_name"
        elif name_norm.startswith(norm_q) or comp_norm.startswith(norm_q):
            score, reason = 85, "prefix"
        elif alias_norm and norm_q in alias_norm:
            score, reason = 80, "alias"
        elif norm_q in name_norm or norm_q in comp_norm:
            score, reason = 70, "substring"
        elif compact_q and (compact_q in compact_name or compact_q in compact_comp):
            score, reason = 60, "compact_substring"
        elif all(tok in combined_text for tok in q_tokens):
            score, reason = 45, "all_tokens"

        if score > 0:
            matches.append(_row_to_summary(row, score, reason))

    # Rank higher score first, then REAL before SYNTHETIC, then alphabetical name
    matches.sort(
        key=lambda m: (
            -m["score"],
            1 if m["is_synthetic"] else 0,
            m["ipo_name"].lower(),
        )
    )
    return matches[: max(1, limit)]


def get_record_by_id(df: pd.DataFrame, ipo_id: str) -> dict[str, Any] | None:
    """Return the single master record matching exact ``ipo_id``, or None."""
    target = str(ipo_id or "").strip()
    if not target:
        return None
    hits = df[df["ipo_id"].astype(str).str.strip() == target]
    if hits.empty:
        return None
    return hits.iloc[0].to_dict()
