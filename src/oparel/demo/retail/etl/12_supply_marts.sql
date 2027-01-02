-- Purchasing and stock. Nobody has reviewed the lineage of this script yet.

DELETE FROM marts.supplier_performance;
INSERT INTO marts.supplier_performance
    (supplier_name, quarter, purchase_value, fill_rate, late_lines)
SELECT s.supplier_name,
       d.quarter,
       ROUND(SUM(f.purchase_value), 2),
       ROUND(1.0 * SUM(f.received_quantity) / SUM(f.ordered_quantity), 3),
       SUM(CASE WHEN f.days_late > 0 THEN 1 ELSE 0 END)
FROM warehouse.fact_purchases AS f
JOIN warehouse.dim_supplier AS s ON s.supplier_key = f.supplier_key
JOIN warehouse.dim_date AS d ON d.date_key = f.ordered_date_key
GROUP BY s.supplier_name, d.quarter;

DELETE FROM marts.stock_cover;
WITH sold AS (
    SELECT s.product_key, SUM(s.quantity) AS quantity
    FROM warehouse.fact_sales AS s
    WHERE s.sold_on > DATE('2026-11-30', '-90 days')
    GROUP BY s.product_key
)
INSERT INTO marts.stock_cover
    (sku, available_quantity, stock_value, sold_last_90_days, days_of_cover)
SELECT p.sku,
       SUM(f.available_quantity),
       ROUND(SUM(f.stock_value), 2),
       COALESCE(MAX(sold.quantity), 0),
       CAST(90.0 * SUM(f.available_quantity) / MAX(sold.quantity) AS INTEGER)
FROM warehouse.fact_stock AS f
JOIN warehouse.dim_product AS p ON p.product_key = f.product_key
LEFT JOIN sold ON sold.product_key = f.product_key
WHERE f.date_key = 20261130
GROUP BY p.sku;
