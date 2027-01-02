"""Master lifecycle schema, validation, IST status logic, and integrity checks.

This module extends the project to cover Indian Mainboard and SME IPOs from
1 January 2020 onwards as well as upcoming and DRHP/pipeline issues — without
modifying ``src/calculations.py``, which remains the single source of truth for
historical GMP error calculations and KPI outputs.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import math
from pathlib import Path
import re
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import pandas as pd

try:
    IST_TZ: timezone | ZoneInfo = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:
    IST_TZ = timezone(timedelta(hours=5, minutes=30), name="IST")

DATE_CUTOFF = date(2020, 1, 1)

MASTER_COLUMNS: list[str] = [
    # Identity & classification
    "ipo_id",
    "ipo_name",
    "company_name",
    "normalized_name",
    "aliases",
    "issue_type",
    "category",
    "exchanges",
    "data_status",
    "is_synthetic",
    "legacy_46_ref",
    "legacy_source",
    # Dates & status
    "opening_date",
    "closing_date",
    "listing_date",
    "drhp_filing_date",
    "sebi_observation_date",
    "date_confidence",
    "status",
    "status_source",
    "issue_year",
    "listing_year",
    # Pricing, size & subscription
    "price_band_low",
    "price_band_high",
    "issue_price",
    "lot_size",
    "issue_size_cr",
    "listing_price",
    "listing_price_exchange",
    "listing_gain_pct",
    "subscription_times",
    "subscription_qib",
    "subscription_nii",
    "subscription_rii",
    # Unofficial GMP (never estimated; null when no dated source exists)
    "gmp",
    "gmp_is_unofficial",
    "gmp_status",
    "gmp_date",
    "gmp_date_precision",
    "gmp_source",
    "gmp_conflict_flag",
    "gmp_conflict_detail",
    "estimated_listing_price",
    "estimated_gain_pct",
    "error_pct_points",
    # Provenance, verification & audit trail
    "source_url",
    "source_domain",
    "additional_sources",
    "source_count",
    "single_source_flag",
    "source_url_type",
    "audit_tier",
    "verification_status",
    "nse_open_check_status",
    "last_verified_date",
    "notes",
    "legacy_notes",
]

VALID_ISSUE_TYPES = {"IPO", "FPO", "RIGHTS", "REIT", "INVIT"}
VALID_CATEGORIES = {"Mainboard", "SME", "UNKNOWN", "DEMO"}
VALID_EXCHANGES = {"NSE", "BSE"}
VALID_DATA_STATUS = {"REAL", "SYNTHETIC"}
VALID_DATE_CONFIDENCE = {"confirmed", "expected", "unknown"}
VALID_GMP_STATUS = {"AVAILABLE", "UNAVAILABLE", "SYNTHETIC"}
VALID_GMP_DATE_PRECISION = {"EXACT_DATE", "PRE_LISTING_WINDOW", "UNAVAILABLE", "SYNTHETIC"}
VALID_GMP_CONFLICT_FLAG = {"YES", "NO", "UNAVAILABLE", "SYNTHETIC"}

ACTIVE_PIPELINE_STATUSES = {
    "Confirmed Upcoming",
    "Expected / Watchlist",
    "Upcoming",
    "DRHP Filed",
    "SEBI Observations Received",
    "RHP Filed",
    "SEBI observations received",
    "DRHP filed, awaiting SEBI observations",
    "Awaiting exchange approval",
    "Publicly announced",
    "Unverified",
}

NON_DATE_OVERRIDE_STATUSES = {
    "Expected / Watchlist",
    "DRHP Filed",
    "SEBI Observations Received",
    "RHP Filed",
    "SEBI observations received",
    "DRHP filed, awaiting SEBI observations",
    "Awaiting exchange approval",
    "Publicly announced",
    "Postponed / Withdrawn",
    "Withdrawn",
    "Cancelled",
    "Lapsed",
    "Rejected",
    "Unverified",
}

VALID_STATUSES = {
    "Listed",
    "Closed awaiting listing",
    "Open",
    "Confirmed Upcoming",
    "Expected / Watchlist",
    "Upcoming",
    "DRHP Filed",
    "SEBI Observations Received",
    "RHP Filed",
    "SEBI observations received",
    "DRHP filed, awaiting SEBI observations",
    "Awaiting exchange approval",
    "Publicly announced",
    "Postponed / Withdrawn",
    "Withdrawn",
    "Cancelled",
    "Lapsed",
    "Rejected",
    "Unverified",
}

_DATE_COLUMNS = [
    "opening_date",
    "closing_date",
    "listing_date",
    "drhp_filing_date",
    "sebi_observation_date",
    "gmp_date",
    "last_verified_date",
]

_FLOAT_COLUMNS = [
    "price_band_low",
    "price_band_high",
    "issue_price",
    "issue_size_cr",
    "listing_price",
    "listing_gain_pct",
    "subscription_times",
    "subscription_qib",
    "subscription_nii",
    "subscription_rii",
    "gmp",
    "estimated_listing_price",
    "estimated_gain_pct",
    "error_pct_points",
]

_INT_COLUMNS = ["issue_year", "listing_year", "lot_size", "source_count"]

_BOOL_COLUMNS = ["is_synthetic", "legacy_46_ref", "gmp_is_unofficial", "single_source_flag"]

_SUFFIX_STOPWORDS = {
    "ipo",
    "limited",
    "ltd",
    "private",
    "pvt",
    "company",
    "co",
    "corporation",
    "corp",
    "india",
    "the",
}


def is_blank(value: Any) -> bool:
    """Return True for None, NaN, empty strings, or whitespace-only strings."""
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    try:
        if pd.isna(value):
            return True
    except (TypeError, ValueError):
        pass
    return str(value).strip() == ""


def parse_iso_date(value: Any) -> date | None:
    """Parse strict YYYY-MM-DD strings into ``datetime.date`` or return None."""
    if is_blank(value):
        return None
    text = str(value).strip()
    if text.upper() == "UNAVAILABLE":
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"Invalid ISO date '{text}' (expected YYYY-MM-DD).") from exc


def parse_bool_flag(value: Any) -> bool:
    """Parse CSV string/bool values into strict Python bool."""
    if isinstance(value, bool):
        return value
    if is_blank(value):
        return False
    text = str(value).strip().lower()
    if text in {"true", "1", "yes", "y"}:
        return True
    if text in {"false", "0", "no", "n"}:
        return False
    raise ValueError(f"Invalid boolean flag '{value}'.")


def normalize_company_name(name: str) -> str:
    """Normalize company/IPO names for deduplication and variant-tolerant matching.

    Strips parenthetical aliases, expands ``&`` to ``and``, removes common Indian
    corporate suffixes (``Ltd``, ``Limited``, ``Pvt``, ``Private``, ``IPO``,
    ``India``, ``Co``, ``Company``), and removes punctuation/whitespace.
    """
    text = str(name or "").lower().strip()
    text = text.replace("&", " and ")
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    tokens = [tok for tok in text.split() if tok not in _SUFFIX_STOPWORDS]
    if not tokens:
        # Fallback if a name consisted solely of stopwords
        tokens = text.split()
    return "".join(tokens)


def extract_aliases(ipo_name: str, company_name: str) -> str:
    """Extract parenthetical aliases (e.g., ``ixigo``, ``FirstCry``) as semicolon text."""
    found: list[str] = []
    seen: set[str] = set()
    for src in (ipo_name, company_name):
        for match in re.findall(r"\(([^)]+)\)", str(src or "")):
            alias = match.strip()
            low = alias.lower()
            if alias and low not in {"india", "not real"} and low not in seen:
                seen.add(low)
                found.append(alias)
    return ";".join(found)


def normalize_exchanges(value: Any) -> str:
    """Normalize exchange strings to sorted canonical ``NSE;BSE`` format."""
    if is_blank(value):
        return ""
    tokens = [
        tok.strip().upper()
        for tok in re.split(r"[;,/|]+", str(value))
        if tok.strip()
    ]
    cleaned: list[str] = []
    for tok in tokens:
        if tok in {"NSE", "NSE EMERGE", "EMERGE"}:
            ex = "NSE"
        elif tok in {"BSE", "BSE SME"}:
            ex = "BSE"
        else:
            raise ValueError(f"Unsupported exchange '{tok}' (expected NSE/BSE).")
        if ex not in cleaned:
            cleaned.append(ex)
    return ";".join(sorted(cleaned))


def generate_ipo_id(
    ipo_name: str,
    company_name: str,
    opening_date: str | None = None,
    listing_date: str | None = None,
    *,
    is_synthetic: bool = False,
) -> str:
    """Generate a deterministic, human-readable unique ID for one IPO issue."""
    if is_synthetic:
        slug = re.sub(r"[^A-Z0-9]+", "-", str(ipo_name).upper()).strip("-")[:28]
        return f"SYNTH-{slug or 'DEMO'}"

    norm = normalize_company_name(company_name) or normalize_company_name(ipo_name)
    slug = re.sub(r"[^a-z0-9]+", "-", str(ipo_name).lower())
    slug = re.sub(r"-ipo$", "", slug).strip("-")[:28] or norm[:28]

    ref_date = opening_date if not is_blank(opening_date) else listing_date
    year_tag = str(ref_date)[:4] if ref_date and not is_blank(ref_date) and str(ref_date)[:4].isdigit() else "PIPE"
    digest_input = f"{norm}|{opening_date or ''}|{listing_date or ''}"
    short_hash = hashlib.sha1(digest_input.encode("utf-8")).hexdigest()[:6].upper()
    return f"IPO-{year_tag}-{slug.upper()}-{short_hash}"


def now_in_ist() -> datetime:
    """Return current timezone-aware datetime in India Standard Time (IST)."""
    return datetime.now(IST_TZ)


def compute_ist_status(
    opening_date: Any,
    closing_date: Any,
    listing_date: Any,
    current_status: str | None = None,
    now_ist: datetime | None = None,
) -> str:
    """Compute IPO lifecycle status in IST from issue dates.

    Pipeline and terminal statuses (DRHP filed, SEBI observations received,
    Awaiting exchange approval, Publicly announced, Withdrawn, Cancelled,
    Lapsed, Rejected) are preserved as-is unless superseded by a listing date.
    """
    status_clean = str(current_status).strip() if not is_blank(current_status) else ""
    open_dt = parse_iso_date(opening_date)
    close_dt = parse_iso_date(closing_date)
    list_dt = parse_iso_date(listing_date)

    ref_now = now_ist if now_ist is not None else now_in_ist()
    if ref_now.tzinfo is None:
        ref_now = ref_now.replace(tzinfo=IST_TZ)
    today_ist = ref_now.astimezone(IST_TZ).date()

    # Explicit terminal/withdrawal/inactive watchlist statuses stay sticky
    if status_clean in {"Postponed / Withdrawn", "Withdrawn", "Cancelled", "Lapsed", "Rejected"}:
        return status_clean

    # Preserve non-date pipeline statuses when no opening/listing dates exist
    if status_clean in NON_DATE_OVERRIDE_STATUSES and open_dt is None and list_dt is None:
        return status_clean

    if list_dt is not None and today_ist >= list_dt:
        return "Listed"
    if close_dt is not None and today_ist > close_dt:
        return "Closed awaiting listing"
    if open_dt is not None and close_dt is not None and open_dt <= today_ist <= close_dt:
        return "Open"
    if open_dt is not None and close_dt is None and today_ist >= open_dt:
        return "Open"
    if open_dt is not None and today_ist < open_dt:
        return status_clean if status_clean in {"Confirmed Upcoming", "RHP Filed"} else "Upcoming"

    return status_clean if status_clean in VALID_STATUSES else "Expected / Watchlist"


def derive_issue_year(opening_date: Any, listing_date: Any) -> int | None:
    """Return opening year when known, otherwise listing year, else None."""
    open_dt = parse_iso_date(opening_date)
    if open_dt is not None:
        return open_dt.year
    list_dt = parse_iso_date(listing_date)
    if list_dt is not None:
        return list_dt.year
    return None


def _parse_float(value: Any, field: str, row_num: int, errors: list[str]) -> float | None:
    if is_blank(value) or str(value).strip().upper() == "UNAVAILABLE":
        return None
    try:
        num = float(str(value).replace(",", "").strip())
    except ValueError:
        errors.append(f"Row {row_num}: {field}='{value}' is not a valid number.")
        return None
    if not math.isfinite(num):
        errors.append(f"Row {row_num}: {field}='{value}' must be finite (not inf/nan).")
        return None
    return num


def _parse_int(value: Any, field: str, row_num: int, errors: list[str]) -> int | None:
    num = _parse_float(value, field, row_num, errors)
    if num is None:
        return None
    if not float(num).is_integer():
        errors.append(f"Row {row_num}: {field}='{value}' must be an integer.")
        return None
    return int(num)


def _issue_dedupe_key(row: dict[str, Any]) -> tuple[str, str]:
    """Build duplicate-detection key: (normalized_name, issue_date_or_pipeline).

    Allows genuinely separate issues from the same issuer on different dates
    while catching ``Ltd/Limited`` and NSE+BSE duplicates of the same IPO.
    """
    norm = str(row["normalized_name"]).strip()
    date_key = str(row["opening_date"] or row["listing_date"] or "NO_DATE").strip()
    return (norm, date_key)


def validate_master(
    df: pd.DataFrame,
    *,
    enforce_cutoff: bool = True,
    allow_non_ipo: bool = False,
) -> pd.DataFrame:
    """Validate master IPO DataFrame and return a clean copy or raise ValueError."""
    missing_cols = [c for c in MASTER_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing master schema columns: {missing_cols}")

    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_dedupe_keys: dict[tuple[str, str], str] = {}
    cleaned_rows: list[dict[str, Any]] = []

    for idx, raw_row in df.reset_index(drop=True).iterrows():
        row_num = idx + 2
        row = {col: raw_row[col] for col in MASTER_COLUMNS}

        for req_txt in ("ipo_id", "ipo_name", "company_name"):
            if is_blank(row[req_txt]):
                errors.append(f"Row {row_num}: {req_txt} is required and cannot be empty.")
            else:
                row[req_txt] = str(row[req_txt]).strip()

        row["normalized_name"] = (
            normalize_company_name(row["company_name"])
            if not is_blank(row["company_name"])
            else ""
        )
        row["aliases"] = "" if is_blank(row["aliases"]) else str(row["aliases"]).strip()

        # Issue type (exclude FPO/Rights/REIT/InvIT by default)
        issue_type = "IPO" if is_blank(row["issue_type"]) else str(row["issue_type"]).strip().upper()
        if issue_type not in VALID_ISSUE_TYPES:
            errors.append(f"Row {row_num}: invalid issue_type '{issue_type}'.")
        elif not allow_non_ipo and issue_type != "IPO":
            errors.append(
                f"Row {row_num}: issue_type '{issue_type}' excluded (only IPO allowed by default)."
            )
        row["issue_type"] = issue_type

        # Category
        category = str(row["category"]).strip() if not is_blank(row["category"]) else "UNKNOWN"
        if category not in VALID_CATEGORIES:
            errors.append(f"Row {row_num}: invalid category '{category}'.")
        row["category"] = category

        # Exchanges
        try:
            row["exchanges"] = normalize_exchanges(row["exchanges"])
        except ValueError as exc:
            errors.append(f"Row {row_num}: {exc}")

        # Data status & synthetic flag
        data_status = str(row["data_status"]).strip().upper() if not is_blank(row["data_status"]) else ""
        if data_status not in VALID_DATA_STATUS:
            errors.append(f"Row {row_num}: data_status must be REAL or SYNTHETIC (got '{row['data_status']}').")
        row["data_status"] = data_status

        try:
            is_synth = parse_bool_flag(row["is_synthetic"])
        except ValueError as exc:
            errors.append(f"Row {row_num}: {exc}")
            is_synth = False
        if data_status == "SYNTHETIC" and not is_synth:
            errors.append(f"Row {row_num}: SYNTHETIC row must have is_synthetic=true.")
        if data_status == "REAL" and is_synth:
            errors.append(f"Row {row_num}: REAL row cannot have is_synthetic=true.")
        row["is_synthetic"] = is_synth

        for bcol in ("legacy_46_ref", "gmp_is_unofficial", "single_source_flag"):
            try:
                row[bcol] = parse_bool_flag(row[bcol])
            except ValueError as exc:
                errors.append(f"Row {row_num}: {bcol}: {exc}")
                row[bcol] = False

        # Dates
        parsed_dates: dict[str, date | None] = {}
        for dcol in _DATE_COLUMNS:
            try:
                dt = parse_iso_date(row[dcol])
                parsed_dates[dcol] = dt
                row[dcol] = dt.strftime("%Y-%m-%d") if dt else ""
            except ValueError as exc:
                errors.append(f"Row {row_num}: {dcol}: {exc}")
                parsed_dates[dcol] = None
                row[dcol] = ""

        # Date confidence
        dc = str(row["date_confidence"]).strip().lower() if not is_blank(row["date_confidence"]) else "unknown"
        if dc not in VALID_DATE_CONFIDENCE:
            errors.append(f"Row {row_num}: invalid date_confidence '{dc}'.")
        row["date_confidence"] = dc

        # Status
        status = str(row["status"]).strip() if not is_blank(row["status"]) else ""
        if status not in VALID_STATUSES:
            errors.append(f"Row {row_num}: invalid status '{status}'.")
        row["status"] = status

        # Date ordering checks
        open_dt = parsed_dates["opening_date"]
        close_dt = parsed_dates["closing_date"]
        list_dt = parsed_dates["listing_date"]
        if open_dt and close_dt and close_dt < open_dt:
            errors.append(f"Row {row_num}: closing_date ({close_dt}) is before opening_date ({open_dt}).")
        if close_dt and list_dt and list_dt < close_dt:
            errors.append(f"Row {row_num}: listing_date ({list_dt}) is before closing_date ({close_dt}).")

        # 1 Jan 2020 cutoff (applies to historical non-pipeline issues)
        if enforce_cutoff and status not in ACTIVE_PIPELINE_STATUSES:
            cutoff_ref = open_dt or list_dt
            if cutoff_ref is not None and cutoff_ref < DATE_CUTOFF:
                errors.append(
                    f"Row {row_num}: issue date {cutoff_ref} is before 2020-01-01 cutoff."
                )

        # Derived year columns
        row["issue_year"] = derive_issue_year(row["opening_date"], row["listing_date"])
        row["listing_year"] = list_dt.year if list_dt else None

        # Numeric fields
        for fcol in _FLOAT_COLUMNS:
            row[fcol] = _parse_float(row[fcol], fcol, row_num, errors)

        for icol in ("lot_size", "source_count"):
            row[icol] = _parse_int(row[icol], icol, row_num, errors)

        if row["issue_price"] is not None and row["issue_price"] <= 0:
            errors.append(f"Row {row_num}: issue_price must be > 0.")
        if row["listing_price"] is not None and row["listing_price"] <= 0:
            errors.append(f"Row {row_num}: listing_price must be > 0.")
        if row["price_band_low"] is not None and row["price_band_low"] <= 0:
            errors.append(f"Row {row_num}: price_band_low must be > 0.")
        if row["price_band_high"] is not None and row["price_band_high"] <= 0:
            errors.append(f"Row {row_num}: price_band_high must be > 0.")
        if (
            row["price_band_low"] is not None
            and row["price_band_high"] is not None
            and row["price_band_high"] < row["price_band_low"]
        ):
            errors.append(f"Row {row_num}: price_band_high < price_band_low.")
        if row["lot_size"] is not None and row["lot_size"] <= 0:
            errors.append(f"Row {row_num}: lot_size must be > 0.")
        if row["issue_size_cr"] is not None and row["issue_size_cr"] <= 0:
            errors.append(f"Row {row_num}: issue_size_cr must be > 0.")
        for scol in ("subscription_times", "subscription_qib", "subscription_nii", "subscription_rii"):
            if row[scol] is not None and row[scol] < 0:
                errors.append(f"Row {row_num}: {scol} cannot be negative.")

        # GMP rules (unofficial, never estimated, null when unavailable)
        gmp_status = str(row["gmp_status"]).strip().upper() if not is_blank(row["gmp_status"]) else "UNAVAILABLE"
        if gmp_status not in VALID_GMP_STATUS:
            errors.append(f"Row {row_num}: invalid gmp_status '{gmp_status}'.")
        row["gmp_status"] = gmp_status

        if row["gmp"] is not None:
            row["gmp_is_unofficial"] = True
            if row["issue_price"] is not None and row["issue_price"] + row["gmp"] <= 0:
                errors.append(f"Row {row_num}: issue_price + gmp must be > 0.")
        elif gmp_status == "AVAILABLE":
            errors.append(f"Row {row_num}: gmp_status=AVAILABLE requires numeric gmp.")

        gmp_prec = (
            str(row["gmp_date_precision"]).strip().upper()
            if not is_blank(row["gmp_date_precision"])
            else "UNAVAILABLE"
        )
        if gmp_prec not in VALID_GMP_DATE_PRECISION:
            errors.append(f"Row {row_num}: invalid gmp_date_precision '{gmp_prec}'.")
        row["gmp_date_precision"] = gmp_prec

        gmp_conf = (
            str(row["gmp_conflict_flag"]).strip().upper()
            if not is_blank(row["gmp_conflict_flag"])
            else "UNAVAILABLE"
        )
        if gmp_conf not in VALID_GMP_CONFLICT_FLAG:
            errors.append(f"Row {row_num}: invalid gmp_conflict_flag '{gmp_conf}'.")
        row["gmp_conflict_flag"] = gmp_conf

        # Source count & single-source flag consistency
        src_count = row["source_count"] if row["source_count"] is not None else 0
        row["source_count"] = src_count
        if data_status == "REAL" and src_count == 1:
            row["single_source_flag"] = True

        # Clean text columns
        for tcol in (
            "legacy_source",
            "status_source",
            "listing_price_exchange",
            "gmp_source",
            "gmp_conflict_detail",
            "source_url",
            "source_domain",
            "additional_sources",
            "source_url_type",
            "audit_tier",
            "verification_status",
            "nse_open_check_status",
            "notes",
            "legacy_notes",
        ):
            row[tcol] = "" if is_blank(row[tcol]) else str(row[tcol]).strip()

        if row["source_url"] and not row["source_url"].startswith(("http://", "https://")):
            errors.append(f"Row {row_num}: source_url must start with http:// or https://.")

        # Unique ipo_id check
        if not is_blank(row["ipo_id"]):
            if row["ipo_id"] in seen_ids:
                errors.append(f"Row {row_num}: duplicate ipo_id '{row['ipo_id']}'.")
            seen_ids.add(row["ipo_id"])

        # Duplicate issue check (normalized name + issue date)
        dkey = _issue_dedupe_key(row)
        if dkey[0]:
            if dkey in seen_dedupe_keys:
                errors.append(
                    f"Row {row_num}: duplicate IPO '{row['ipo_name']}' matches '{seen_dedupe_keys[dkey]}' "
                    f"on normalized name '{dkey[0]}' and date '{dkey[1]}'."
                )
            else:
                seen_dedupe_keys[dkey] = row["ipo_name"]

        cleaned_rows.append(row)

    if errors:
        raise ValueError("\n".join(errors))

    out = pd.DataFrame(cleaned_rows, columns=MASTER_COLUMNS)
    # Keep nullable integer columns cleanly typed as Int64
    for icol in _INT_COLUMNS:
        out[icol] = pd.array(out[icol].tolist(), dtype="Int64")
    return out


def find_potential_duplicates(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Return groups sharing ``normalized_name`` for manual/logged merge review."""
    work = df.copy()
    work["_norm"] = work["company_name"].map(normalize_company_name)
    dups: list[dict[str, Any]] = []
    for norm, group in work.groupby("_norm"):
        if norm and len(group) > 1:
            dups.append(
                {
                    "normalized_name": norm,
                    "count": int(len(group)),
                    "ipo_ids": group["ipo_id"].tolist(),
                    "ipo_names": group["ipo_name"].tolist(),
                    "opening_dates": group["opening_date"].tolist(),
                    "listing_dates": group["listing_date"].tolist(),
                }
            )
    return dups


def load_master(path: Path | str, *, validate_rows: bool = True) -> pd.DataFrame:
    """Load ``data/ipo_master.csv`` preserving empty cells cleanly."""
    master_path = Path(path)
    if not master_path.exists():
        raise FileNotFoundError(f"Master dataset not found: {master_path}")
    raw = pd.read_csv(master_path, dtype=str, keep_default_na=False)
    if validate_rows:
        return validate_master(raw)
    return raw


def save_master(df: pd.DataFrame, path: Path | str, *, validate_rows: bool = True) -> Path:
    """Validate and atomically write ``data/ipo_master.csv``."""
    out_df = validate_master(df) if validate_rows else df[MASTER_COLUMNS].copy()
    serializable = out_df.copy()

    for col in _BOOL_COLUMNS:
        serializable[col] = serializable[col].map(lambda v: "true" if bool(v) else "false")

    for col in _INT_COLUMNS:
        serializable[col] = serializable[col].map(
            lambda v: "" if is_blank(v) else str(int(v))
        )

    for col in _FLOAT_COLUMNS:
        serializable[col] = serializable[col].map(
            lambda v: "" if is_blank(v) else str(round(float(v), 4)).rstrip("0").rstrip(".")
            if "." in str(round(float(v), 4))
            else str(round(float(v), 4))
        )

    master_path = Path(path)
    master_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = master_path.with_suffix(".csv.tmp")
    serializable.to_csv(tmp_path, index=False, lineterminator="\n")
    tmp_path.replace(master_path)
    return master_path


def check_legacy_46_integrity(
    master_df: pd.DataFrame,
    legacy_csv_path: Path | str,
    unavailable_csv_path: Path | str | None = None,
) -> dict[str, Any]:
    """Verify every legacy REAL record (46), Demo IPO, and Capital SFB are intact."""
    legacy_raw = pd.read_csv(legacy_csv_path, keep_default_na=False)
    legacy_real = legacy_raw[legacy_raw["data_status"] == "REAL"].copy()
    legacy_synth = legacy_raw[legacy_raw["data_status"] == "SYNTHETIC"].copy()

    mismatches: list[str] = []
    matched_real = 0

    by_name = {
        str(r["ipo_name"]).strip(): r
        for _, r in master_df.iterrows()
    }

    for _, lr in legacy_real.iterrows():
        name = str(lr["ipo_name"]).strip()
        mr = by_name.get(name)
        if mr is None:
            mismatches.append(f"MISSING REAL RECORD: {name}")
            continue
        if not bool(mr["legacy_46_ref"]):
            mismatches.append(f"{name}: legacy_46_ref is not true")
        if str(mr["data_status"]) != "REAL":
            mismatches.append(f"{name}: data_status changed to {mr['data_status']}")
        if str(mr["company_name"]).strip() != str(lr["company_name"]).strip():
            mismatches.append(f"{name}: company_name mismatch")
        if str(mr["listing_date"]).strip() != str(lr["listing_date"]).strip():
            mismatches.append(f"{name}: listing_date mismatch")
        if str(mr["source_url"]).strip() != str(lr["source_url"]).strip():
            mismatches.append(f"{name}: source_url mismatch")
        if str(mr["legacy_notes"]).strip() != str(lr["notes"]).strip():
            mismatches.append(f"{name}: legacy_notes mismatch")

        for lcol, mcol in (
            ("issue_price", "issue_price"),
            ("gmp", "gmp"),
            ("actual_listing_price", "listing_price"),
            ("subscription_times", "subscription_times"),
        ):
            lv = float(lr[lcol])
            mv = mr[mcol]
            if is_blank(mv) or abs(float(mv) - lv) > 1e-6:
                mismatches.append(f"{name}: {lcol} mismatch (legacy={lv}, master={mv})")

        matched_real += 1

    # Confirm synthetic Demo IPO preserved
    matched_synth = 0
    for _, sr in legacy_synth.iterrows():
        name = str(sr["ipo_name"]).strip()
        mr = by_name.get(name)
        if mr is None:
            mismatches.append(f"MISSING SYNTHETIC RECORD: {name}")
            continue
        if str(mr["data_status"]) != "SYNTHETIC" or not bool(mr["is_synthetic"]):
            mismatches.append(f"{name}: synthetic flags not preserved")
        matched_synth += 1

    # Confirm Capital Small Finance Bank (or any unavailable-GMP audit rows) preserved with NULL GMP
    matched_unavailable = 0
    if unavailable_csv_path and Path(unavailable_csv_path).exists():
        unavail_raw = pd.read_csv(unavailable_csv_path, keep_default_na=False)
        for _, ur in unavail_raw.iterrows():
            name = str(ur["ipo_name"]).strip()
            mr = by_name.get(name)
            if mr is None:
                mismatches.append(f"MISSING UNAVAILABLE-GMP RECORD: {name}")
                continue
            if not is_blank(mr["gmp"]):
                mismatches.append(f"{name}: expected NULL GMP, got {mr['gmp']}")
            if str(mr["gmp_status"]) != "UNAVAILABLE":
                mismatches.append(f"{name}: expected gmp_status=UNAVAILABLE, got {mr['gmp_status']}")
            matched_unavailable += 1

    return {
        "ok": len(mismatches) == 0,
        "legacy_real_expected": int(len(legacy_real)),
        "legacy_real_matched": matched_real,
        "legacy_synth_expected": int(len(legacy_synth)),
        "legacy_synth_matched": matched_synth,
        "unavailable_matched": matched_unavailable,
        "mismatches": mismatches,
    }
