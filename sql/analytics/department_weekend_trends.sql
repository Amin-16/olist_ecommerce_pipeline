SELECT
    dp.category_english,
    dd.is_weekend,
    COUNT(*)                       AS items_sold,
    COUNT(DISTINCT foi.order_id)   AS distinct_orders,
    ROUND(SUM(foi.price)::numeric, 2)       AS total_revenue,
    ROUND(AVG(foi.price)::numeric, 2)       AS avg_item_price
FROM fact_order_items foi
JOIN fact_orders fo   ON foi.order_id  = fo.order_id
JOIN dim_date dd      ON fo.purchase_date_key = dd.date_key
JOIN dim_products dp  ON foi.product_id = dp.product_id
GROUP BY dp.category_english, dd.is_weekend
ORDER BY dp.category_english, dd.is_weekend;