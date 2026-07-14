import unicodedata
from pathlib import Path

import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")


def load_csv(filename):
    path = RAW_DIR / filename

    return pd.read_csv(path)



def clean_city_name(city):
    if pd.isna(city):
        return city
    city = city.strip().lower()
    city = unicodedata.normalize("NFKD", city)
    city = "".join(char for char in city if not unicodedata.combining(char))
    return city


def clean_geolocation(geo_raw):
    
    geo = geo_raw.drop_duplicates()
    geo["city"] = geo["geolocation_city"].apply(clean_city_name)

    clean = geo.groupby("geolocation_zip_code_prefix").agg(
        lat=("geolocation_lat", "mean"),
        lng=("geolocation_lng", "mean"),
        city=("city", lambda x: x.mode()[0]),        
        state=("geolocation_state", lambda x: x.mode()[0]),
    ).reset_index()

    clean = clean.rename(columns={"geolocation_zip_code_prefix": "zip_code_prefix"})
    return clean


def build_dim_date(orders):
    
    date_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    all_dates = pd.concat([orders[col] for col in date_columns]).dropna()

    start_date = all_dates.min().normalize()
    end_date = all_dates.max().normalize()
    date_range = pd.date_range(start_date, end_date, freq="D")

    dim_date = pd.DataFrame({"full_date": date_range})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["year"] = dim_date["full_date"].dt.year
    dim_date["quarter"] = dim_date["full_date"].dt.quarter
    dim_date["month"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%B")
    dim_date["day"] = dim_date["full_date"].dt.day
    dim_date["day_name"] = dim_date["full_date"].dt.strftime("%A")
    dim_date["is_weekend"] = dim_date["day_name"].isin(["Saturday", "Sunday"])

    return dim_date


def build_lookup_table(column, id_name, name_name):

    unique_values = sorted(column.dropna().unique())
    return pd.DataFrame({id_name: range(1, len(unique_values) + 1), name_name: unique_values})


def clean_products(products_raw, translation):
    
    products = products_raw.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    products = products.merge(translation, on="product_category_name", how="left")
    products["category_english"] = products["product_category_name_english"].fillna("unknown")
    return products


def main():
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    
    orders = load_csv("olist_orders_dataset.csv")
    order_items = load_csv("olist_order_items_dataset.csv")
    payments = load_csv("olist_order_payments_dataset.csv")
    reviews = load_csv("olist_order_reviews_dataset.csv")
    products_raw = load_csv("olist_products_dataset.csv")
    customers_raw = load_csv("olist_customers_dataset.csv")
    sellers_raw = load_csv("olist_sellers_dataset.csv")
    geo_raw = load_csv("olist_geolocation_dataset.csv")
    translation = load_csv("product_category_name_translation.csv")

    order_date_cols = [
        "order_purchase_timestamp", "order_approved_at",
        "order_delivered_carrier_date", "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]
    for col in order_date_cols:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")

    order_items["shipping_limit_date"] = pd.to_datetime(order_items["shipping_limit_date"])
    reviews["review_creation_date"] = pd.to_datetime(reviews["review_creation_date"])
    reviews["review_answer_timestamp"] = pd.to_datetime(reviews["review_answer_timestamp"])

    print("Cleaning geolocation...")
    dim_geolocation = clean_geolocation(geo_raw)

    print("Building date dimension...")
    dim_date = build_dim_date(orders)

    print("Building status and payment-type lookup tables...")
    dim_status = build_lookup_table(orders["order_status"], "status_id", "status_name")
    dim_payment_type = build_lookup_table(payments["payment_type"], "payment_type_id", "payment_type_name")

    print("Cleaning products...")
    dim_products = clean_products(products_raw, translation)

    dim_customers = customers_raw.rename(columns={"customer_zip_code_prefix": "zip_code_prefix"})
    dim_customers = dim_customers[["customer_id", "customer_unique_id", "zip_code_prefix"]]

    dim_sellers = sellers_raw.rename(columns={"seller_zip_code_prefix": "zip_code_prefix"})
    dim_sellers = dim_sellers[["seller_id", "zip_code_prefix"]]

    print("Building fact_orders...")
    orders = orders.merge(dim_status, left_on="order_status", right_on="status_name")
    fact_orders = pd.DataFrame({
        "order_id": orders["order_id"],
        "customer_id": orders["customer_id"],
        "status_id": orders["status_id"],
        "purchase_date_key": orders["order_purchase_timestamp"].dt.strftime("%Y%m%d"),
        "approved_date_key": orders["order_approved_at"].dt.strftime("%Y%m%d"),
        "delivered_carrier_date_key": orders["order_delivered_carrier_date"].dt.strftime("%Y%m%d"),
        "delivered_customer_date_key": orders["order_delivered_customer_date"].dt.strftime("%Y%m%d"),
        "estimated_delivery_date_key": orders["order_estimated_delivery_date"].dt.strftime("%Y%m%d"),
    })
    
    fact_orders["is_delivered"] = (
        (orders["order_status"] == "delivered") & orders["order_delivered_customer_date"].notna()
    )

    print("Building fact_order_items...")
    fact_order_items = order_items.copy()
    fact_order_items["shipping_limit_date_key"] = order_items["shipping_limit_date"].dt.strftime("%Y%m%d")
    fact_order_items = fact_order_items[[
        "order_id", "order_item_id", "product_id", "seller_id",
        "shipping_limit_date_key", "price", "freight_value",
    ]]

    print("Building fact_payments...")
    payments = payments.merge(dim_payment_type, left_on="payment_type", right_on="payment_type_name")
    fact_payments = payments[[
        "order_id", "payment_sequential", "payment_type_id",
        "payment_installments", "payment_value",
    ]]

    print("Building fact_reviews...")
    fact_reviews = pd.DataFrame({
        "review_id": reviews["review_id"],
        "order_id": reviews["order_id"],
        "review_score": reviews["review_score"],
        "review_creation_date_key": reviews["review_creation_date"].dt.strftime("%Y%m%d"),
        "review_answer_date_key": reviews["review_answer_timestamp"].dt.strftime("%Y%m%d"),
        "has_comment_title": reviews["review_comment_title"].notna(),
        "has_comment_message": reviews["review_comment_message"].notna(),
    })

    outputs = {
        "dim_date": dim_date,
        "dim_status": dim_status,
        "dim_payment_type": dim_payment_type,
        "dim_geolocation": dim_geolocation,
        "dim_products": dim_products,
        "dim_customers": dim_customers,
        "dim_sellers": dim_sellers,
        "fact_orders": fact_orders,
        "fact_order_items": fact_order_items,
        "fact_payments": fact_payments,
        "fact_reviews": fact_reviews,
    }

    print("\nRow counts:")
    for name, df in outputs.items():
        print(f"  {name}: {len(df):,} rows")
        df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)

    print(f"\nDone. Clean files written to {CLEAN_DIR}/")


if __name__ == "__main__":
    main()