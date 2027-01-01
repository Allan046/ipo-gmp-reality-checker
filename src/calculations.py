import pandas as pd

REQUIRED = ["ipo_name", "company_name", "issue_price", "gmp",
            "actual_listing_price", "listing_date", "subscription_times",
            "data_status", "source_url", "notes"]


def validate(df):
    """Check the data. Return clean data, or raise an error listing problems."""
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    df = df.copy()
    errors = []

    def check(bad_rows, message):
        for i in df.index[bad_rows]:
            errors.append(f"Row {i + 2}: {message}")  # +2 matches the CSV line

    for col in ["ipo_name", "company_name"]:
        check(df[col].fillna("").astype(str).str.strip() == "", f"{col} is empty")

    for col in ["issue_price", "gmp", "actual_listing_price", "subscription_times"]:
        numbers = pd.to_numeric(df[col], errors="coerce")  # bad text becomes blank
        check(numbers.isna() & df[col].notna(), f"{col} is not a number")
        df[col] = numbers

    check(df["issue_price"].isna() | (df["issue_price"] <= 0), "issue_price must be above 0")
    check(df["gmp"].isna(), "gmp is required (it can be 0 or negative)")
    check(df["issue_price"] + df["gmp"] <= 0, "issue_price + gmp must be above 0")
    check(df["actual_listing_price"] <= 0, "actual_listing_price must be above 0")
    check(df["subscription_times"] < 0, "subscription_times cannot be negative")

    dates = pd.to_datetime(df["listing_date"], format="%Y-%m-%d", errors="coerce")
    check(dates.isna(), "listing_date must look like 2024-09-16")
    df["listing_date"] = dates

    check(~df["data_status"].isin(["REAL", "SYNTHETIC"]), "data_status must be REAL or SYNTHETIC")
    check(df["ipo_name"].astype(str).str.strip().str.lower().duplicated(), "duplicate IPO")

    if errors:
        raise ValueError("\n".join(errors))
    return df


def add_calculations(df):
    df = df.copy()
    issue = df["issue_price"]
    df["estimated_listing_price"] = issue + df["gmp"]
    df["estimated_gain_pct"] = df["gmp"] / issue * 100
    df["actual_gain_pct"] = (df["actual_listing_price"] - issue) / issue * 100
    # Positive error means the stock listed ABOVE the GMP estimate
    df["error_pct_points"] = df["actual_gain_pct"] - df["estimated_gain_pct"]
    return df


def load_data(path):
    try:
        raw = pd.read_csv(path)
    except FileNotFoundError:
        raise ValueError(f"File not found: {path}")
    except pd.errors.EmptyDataError:
        raise ValueError(f"File is empty: {path}")
    return add_calculations(validate(raw))
