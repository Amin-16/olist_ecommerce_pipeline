
CREATE TABLE dim_date (
    date_key             INT PRIMARY KEY,          
    full_date            DATE NOT NULL UNIQUE,
    year                 SMALLINT NOT NULL,
    quarter              SMALLINT NOT NULL,
    month                SMALLINT NOT NULL,
    month_name           VARCHAR(20) NOT NULL,
    day                  SMALLINT NOT NULL,
    day_of_week          SMALLINT NOT NULL,        
    day_name             VARCHAR(20) NOT NULL,
    is_weekend           BOOLEAN NOT NULL
);

CREATE TABLE dim_status (
    status_id            SMALLSERIAL PRIMARY KEY,
    status_name          VARCHAR(32) NOT NULL UNIQUE
);

CREATE TABLE dim_payment_type (
    payment_type_id      SMALLSERIAL PRIMARY KEY,
    payment_type_name    VARCHAR(20) NOT NULL UNIQUE   -- credit_card, boleto, voucher, debit_card, not_defined
);

CREATE TABLE dim_geolocation (
    zip_code_prefix      INT PRIMARY KEY,
    city                 VARCHAR(100) NOT NULL,
    state                CHAR(2) NOT NULL,
    lat                  NUMERIC(9,6) NOT NULL,
    lng                  NUMERIC(9,6) NOT NULL
);

CREATE TABLE dim_customers (
    customer_id          VARCHAR(32) PRIMARY KEY,
    customer_unique_id   VARCHAR(32) NOT NULL,
    zip_code_prefix      INT NOT NULL REFERENCES dim_geolocation(zip_code_prefix)
);

CREATE TABLE dim_sellers (
    seller_id            VARCHAR(32) PRIMARY KEY,
    zip_code_prefix      INT NOT NULL REFERENCES dim_geolocation(zip_code_prefix)
);

CREATE TABLE dim_products (
    product_id                  VARCHAR(32) PRIMARY KEY,
    category_english            VARCHAR(100) NOT NULL DEFAULT 'unknown',
    product_name_length         SMALLINT,     
    product_description_length  SMALLINT,     
    product_photos_qty          SMALLINT,
    product_weight_g            INT,
    product_length_cm           NUMERIC(6,2),
    product_height_cm           NUMERIC(6,2),
    product_width_cm            NUMERIC(6,2)
);

CREATE TABLE fact_orders (
    order_id                        VARCHAR(32) PRIMARY KEY,
    customer_id                     VARCHAR(32) NOT NULL REFERENCES dim_customers(customer_id),
    status_id                       SMALLINT NOT NULL REFERENCES dim_status(status_id),
    purchase_date_key               INT NOT NULL REFERENCES dim_date(date_key),
    approved_date_key               INT REFERENCES dim_date(date_key),      --order may never have been approved
    delivered_carrier_date_key      INT REFERENCES dim_date(date_key),      -- never shipped
    delivered_customer_date_key     INT REFERENCES dim_date(date_key),      --  never arrived
    estimated_delivery_date_key     INT NOT NULL REFERENCES dim_date(date_key),
    is_delivered                    BOOLEAN NOT NULL
);

CREATE TABLE fact_order_items (
    order_id                VARCHAR(32) NOT NULL REFERENCES fact_orders(order_id),
    order_item_id            SMALLINT NOT NULL,
    product_id               VARCHAR(32) NOT NULL REFERENCES dim_products(product_id),
    seller_id                VARCHAR(32) NOT NULL REFERENCES dim_sellers(seller_id),
    shipping_limit_date_key  INT NOT NULL REFERENCES dim_date(date_key),
    price                    NUMERIC(10,2) NOT NULL,
    freight_value            NUMERIC(10,2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE fact_payments (
    order_id             VARCHAR(32) NOT NULL REFERENCES fact_orders(order_id),
    payment_sequential   SMALLINT NOT NULL,
    payment_type_id      SMALLINT NOT NULL REFERENCES dim_payment_type(payment_type_id),
    payment_installments SMALLINT NOT NULL,
    payment_value        NUMERIC(10,2) NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE fact_reviews (
    review_id                 VARCHAR(32) PRIMARY KEY,
    order_id                  VARCHAR(32) NOT NULL REFERENCES fact_orders(order_id),
    review_score              SMALLINT NOT NULL CHECK (review_score BETWEEN 1 AND 5),
    review_creation_date_key  INT NOT NULL REFERENCES dim_date(date_key),
    review_answer_date_key    INT REFERENCES dim_date(date_key),
    has_comment_title         BOOLEAN NOT NULL,
    has_comment_message       BOOLEAN NOT NULL
);

CREATE INDEX idx_orders_customer      ON fact_orders(customer_id);
CREATE INDEX idx_orders_purchase_date ON fact_orders(purchase_date_key);
CREATE INDEX idx_fact_items_product   ON fact_order_items(product_id);
CREATE INDEX idx_fact_items_seller    ON fact_order_items(seller_id);
CREATE INDEX idx_fact_payments_order  ON fact_payments(order_id);
CREATE INDEX idx_fact_reviews_order   ON fact_reviews(order_id);