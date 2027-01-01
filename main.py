from pathlib import Path
from src.calculations import load_data

DATA = Path(__file__).parent / "data" / "ipo_data.csv"

try:
    df = load_data(DATA)
except ValueError as error:
    print("Data problem:\n", error)
    raise SystemExit(1)

columns = ["ipo_name", "estimated_listing_price", "actual_listing_price",
           "actual_gain_pct", "error_pct_points", "data_status"]
print(df[columns].round(2).to_string(index=False))
