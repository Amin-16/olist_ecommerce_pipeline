SELECT COUNT(*) FROM fact_order_items
JOIN fact_orders ON fact_order_items.order_id = fact_orders.order_id
JOIN dim_products ON fact_order_items.product_id = dim_products.product_id;