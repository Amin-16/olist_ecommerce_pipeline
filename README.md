# Olist Data Warehouse Pipeline

A data engineering pipeline that cleans Brazil's Olist e-commerce dataset
(~100K orders, ~1M raw geolocation rows) and loads it into a PostgreSQL
data warehouse designed for analytical querying.

## Why this dataset

The Olist Brazilian E-Commerce dataset (public, via Kaggle) is a real,
multi-table relational dataset with genuine data quality issues — missing
values, inconsistent text encoding, duplicate records — rather than a
pre-cleaned tutorial dataset. It was chosen specifically to practice the
full pipeline: inspecting raw data, making and justifying cleaning
decisions, designing a warehouse schema, and writing analytical SQL
against it.

## Warehouse design

![DWH Schema](erd/olist_schema.png)

This is a **galaxy schema ** with one 
snowflaked dimension — not a pure star schema. 

**Four fact tables, at different grains:**

| Table | Grain | Why it's separate |
|---|---|---|
| `fact_orders` | one row per order | Accumulating snapshot fact tracking an order's progress through purchase -> approval -> shipping -> delivery. Shared by the three facts below. |
| `fact_order_items` | one row per item per order | The core transactional fact — price, freight, product, seller. |
| `fact_payments` | one row per payment record | Kept separate from order_items because **2,961 real orders have more than one payment row** — collapsing them would force duplication or data loss. |
| `fact_reviews` | one row per review | Stores the score and `has_comment_title` / `has_comment_message` booleans instead of raw comment text, since 88%/59% of those text fields are null and the text itself isn't needed for the planned analytics. |

**Seven dimension tables:** `dim_customers`, `dim_sellers`, `dim_products`,
`dim_date`, `dim_status`, `dim_payment_type`, `dim_geolocation`.

**The one snowflaked dimension — `dim_geolocation`:** both `dim_customers`
and `dim_sellers` reference a shared geolocation table instead of each
carrying their own city/state/lat/lng. This came directly from a finding
during inspection: the raw geolocation file has 1,000,163 rows collapsing
to only 19,015 unique zip prefixes, with heavy duplication and inconsistent
city-name spelling (accents, casing, junk characters). Denormalizing that
into two places would mean cleaning it twice and risking the copies
drifting out of sync. The cost accepted is one extra join whenever a
query needs a customer's or seller's location.



## Data quality findings

These are the concrete issues found during inspection (notebooks/data_exploration.ipynb), and the decision
made for each:

| Table | Finding | Decision |
|---|---|---|
| `orders` | Null delivery timestamps (160 / 1,783 / 2,965 rows for approved / shipped / delivered) | Kept null (meaningful — order never reached that stage), added `is_delivered` boolean |
| `order_reviews` | 88% / 59% null rate on comment title / message | Kept null, preserved only as a boolean signal (`has_comment_title`, `has_comment_message`) |
| `order_reviews` | Small number of duplicate `review_id` rows in raw data | Deduplicated on `review_id` before loading |
| `products` | 610 rows missing category and metadata | Defaulted category to `"unknown"` rather than dropping, to preserve FK integrity with order_items |
| `products` | Misspelled source columns (`lenght`) | Renamed to `length` |
| `order_payments` | 2,961 orders have more than one payment row | Modeled as a separate fact table (`fact_payments`) at the payment-row grain |
| `geolocation` | 261,831 exact duplicate rows (out of 1,000,163) | Dropped before aggregating |
| `geolocation` | ~53 distinct lat/lng values per zip prefix on average | Collapsed to one row per prefix using mean lat/lng |
| `geolocation` | 8,011 city-name string variants for ~5,570 real municipalities (accents, casing, junk characters, e.g. `abaete` vs `abaeté`) | Normalized: lowercased, stripped accents and non-alphanumeric characters, took the most frequent (modal) spelling per zip prefix |
| `customers` / `sellers` | 278 customers and 7 sellers reference a zip code prefix with no matching row in geolocation (incomplete source coverage) | Filtered out, with the drop cascading to any order/item/payment/review that referenced them, and the count printed at runtime rather than silently dropped |

## Analytics output

**Query 1 — Department performance, weekday vs. weekend:**

![Department weekend trends query result](analytics_output/department_weekend_trends.png)


**Query 2 — High-rated, low-volume categories:**

![High-rated low-volume categories query result](analytics_output/high_rate_low_demand_category.png)

**Query 3 — Late delivery rate by state:**

![Late delivery rate by state query result](analytics_output/late_delivery_by_states.png)


## How to run it

**1. Get the data.** Download from
[Kaggle: Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
unzip into `data/raw/`.

**2. Set up a virtual environment and install dependencies:**
```bash
python3 -m venv venv
source venv/bin/activate
pip install pandas psycopg2-binary sqlalchemy
```

**3. Run the cleaner:**
```bash
python cleaner/clean.py
```
Produces 11 clean CSVs in `data/clean/`, with console output showing row
counts and any rows dropped for referential integrity.

**4. Create the database and schema:**
```bash
sudo -u postgres psql -c "CREATE DATABASE olist_dwh;"
sudo -u postgres psql -d olist_dwh -f sql/ddl/schema.sql
```

**5. Load the clean data:**
```bash
export DB_URL="postgresql://postgres:yourpassword@localhost:5432/olist_dwh"
python cleaner/load.py
```

**6. Run the analytical queries:**
```bash
sudo -u postgres psql -d olist_dwh -f sql/analytics/01_department_weekend_trends.sql
sudo -u postgres psql -d olist_dwh -f sql/analytics/02_high_rated_low_volume_categories.sql
sudo -u postgres psql -d olist_dwh -f sql/analytics/03_late_delivery_by_state.sql
```


## Project structure

```
olist-ingestion-pipeline/
├── cleaner/
│   ├── clean.py          
│   ├── load.py           
│   └── requirements.txt
├── sql/
│   ├── ddl/
│   │   └── schema.sql     
│   └── analytics/
│       ├── 01_department_weekend_trends.sql
│       ├── 02_high_rate_low_demand_category.sql
│       └── 03_late_delivery_by_state.sql
├── erd/
│   └── olist_schema.png
├── data/                   # gitignored — see "How to run it" to populate
└── README.md
```