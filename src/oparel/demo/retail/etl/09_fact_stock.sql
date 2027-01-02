-- Stock per article, site and month end. Reserved goods do not count as available.

DELETE FROM warehouse.fact_stock;
INSERT INTO warehouse.fact_stock
    (product_key, site_code, date_key, available_quantity, stock_value)
SELECT p.product_key,
       s.site_code,
       d.date_key,
       s.quantity_on_hand - s.quantity_reserved,
       ROUND(s.quantity_on_hand * p.standard_cost, 2)
FROM staging.stg_stock AS s
JOIN warehouse.dim_product AS p ON p.sku = s.article_no
JOIN warehouse.dim_date AS d ON d.calendar_date = s.stock_date;
