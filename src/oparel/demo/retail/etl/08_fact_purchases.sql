-- One row per purchase order line with the goods received for it.

DELETE FROM warehouse.fact_purchases;
WITH received AS (
    SELECT r.purchase_no, r.line_no, SUM(r.quantity) AS quantity, MAX(r.received_on) AS last_on
    FROM staging.stg_receipts AS r
    GROUP BY r.purchase_no, r.line_no
)
INSERT INTO warehouse.fact_purchases
    (purchase_no, line_no, supplier_key, product_key, ordered_date_key, ordered_quantity,
     received_quantity, purchase_value, days_late)
SELECT l.purchase_no,
       l.line_no,
       l.supplier_no,
       p.product_key,
       d.date_key,
       l.quantity,
       COALESCE(received.quantity, 0),
       ROUND(l.quantity * l.net_price, 2),
       CAST(JULIANDAY(received.last_on) - JULIANDAY(l.promised_on) AS INTEGER)
FROM staging.stg_purchase_lines AS l
JOIN warehouse.dim_product AS p ON p.sku = l.article_no
JOIN warehouse.dim_date AS d ON d.calendar_date = l.ordered_on
LEFT JOIN received ON received.purchase_no = l.purchase_no AND received.line_no = l.line_no;
