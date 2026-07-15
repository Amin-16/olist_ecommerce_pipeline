SELECT
    dg.state,
    COUNT(*)                                              AS delivered_orders,
    SUM(CASE WHEN actual.full_date > estimated.full_date
             THEN 1 ELSE 0 END)                           AS late_orders,
    ROUND(
        100.0 * SUM(CASE WHEN actual.full_date > estimated.full_date THEN 1 ELSE 0 END)
        / COUNT(*), 2
    )                                                      AS late_percentage
FROM fact_orders fo
JOIN dim_customers dc   ON fo.customer_id = dc.customer_id
JOIN dim_geolocation dg ON dc.zip_code_prefix = dg.zip_code_prefix
JOIN dim_date estimated ON fo.estimated_delivery_date_key = estimated.date_key
JOIN dim_date actual    ON fo.delivered_customer_date_key = actual.date_key
WHERE fo.is_delivered = TRUE
GROUP BY dg.state
HAVING COUNT(*) >= 20   
ORDER BY late_percentage DESC;