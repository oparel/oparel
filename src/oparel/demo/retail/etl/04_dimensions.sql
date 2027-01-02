-- Builds the dimensions every fact table refers to.

DELETE FROM warehouse.dim_date;
WITH days (day) AS (
    SELECT DATE('2025-01-01')
    UNION ALL
    SELECT DATE(day, '+1 day') FROM days WHERE day < '2026-12-31'
)
INSERT INTO warehouse.dim_date (date_key, calendar_date, month, quarter, year)
SELECT CAST(STRFTIME('%Y%m%d', d.day) AS INTEGER),
       d.day,
       STRFTIME('%Y-%m', d.day),
       STRFTIME('%Y', d.day) || '-Q' || ((STRFTIME('%m', d.day) + 2) / 3),
       CAST(STRFTIME('%Y', d.day) AS INTEGER)
FROM days AS d;

DELETE FROM warehouse.dim_customer;
INSERT INTO warehouse.dim_customer (customer_key, customer_no, segment, country, customer_since)
SELECT c.customer_id, c.customer_no, c.segment, n.name, c.registered_on
FROM staging.stg_customers AS c
JOIN staging.stg_countries AS n ON n.country_code = c.country_code;

DELETE FROM warehouse.dim_product;
INSERT INTO warehouse.dim_product
    (product_key, sku, product_name, category, list_price, standard_cost)
SELECT p.product_id,
       p.sku,
       p.name,
       COALESCE(parent.name, c.name),
       p.list_price,
       a.standard_cost
FROM staging.stg_products AS p
JOIN staging.stg_categories AS c ON c.category_id = p.category_id
LEFT JOIN staging.stg_categories AS parent ON parent.category_id = c.parent_id
JOIN staging.stg_articles AS a ON a.article_no = p.sku;

DELETE FROM warehouse.dim_supplier;
INSERT INTO warehouse.dim_supplier (supplier_key, supplier_name, country, payment_days)
SELECT s.supplier_no, s.name, COALESCE(n.name, s.country_code), s.payment_days
FROM staging.stg_suppliers AS s
LEFT JOIN staging.stg_countries AS n ON n.country_code = s.country_code;
