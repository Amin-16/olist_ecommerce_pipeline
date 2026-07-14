import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

CLEAN_DIR = Path("data/clean")

DB_URL = os.environ.get("DB_URL", "postgresql://postgres@localhost:5432/olist_dwh")

LOAD_ORDER = [
    "dim_date",
    "dim_status",
    "dim_payment_type",
    "dim_geolocation",
    "dim_products",
    "dim_customers",
    "dim_sellers",
    "fact_orders",
    "fact_order_items",
    "fact_payments",
    "fact_reviews",
]


def main():
    engine = create_engine(DB_URL)

    for table_name in LOAD_ORDER:
        csv_path = CLEAN_DIR / f"{table_name}.csv"
        print(f"Loading {table_name}")
        df = pd.read_csv(csv_path)
        df.to_sql(table_name, engine, if_exists="append", index=False)
        print(f"{len(df):,} rows loaded")


if __name__ == "__main__":
    main()