SELECT
    dp.category_english,
    COUNT(DISTINCT foi.order_id)      AS order_count,
    ROUND(AVG(fr.review_score)::numeric, 2)  AS avg_review_score
FROM fact_order_items foi
JOIN dim_products dp   ON foi.product_id = dp.product_id
JOIN fact_reviews fr   ON foi.order_id   = fr.order_id
GROUP BY dp.category_english
HAVING COUNT(DISTINCT foi.order_id) >= 10   
   AND AVG(fr.review_score) >= 4.0          
ORDER BY order_count ASC, avg_review_score DESC
LIMIT 20;