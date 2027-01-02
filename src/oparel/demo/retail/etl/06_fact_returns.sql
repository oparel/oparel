-- One row per return. The value comes from the sale it belongs to.

DELETE FROM warehouse.fact_returns;
INSERT INTO warehouse.fact_returns
    (return_key, sales_key, date_key, product_key, reason_code, returned_quantity,
     returned_revenue)
SELECT r.return_id,
       s.sales_key,
       d.date_key,
       s.product_key,
       r.reason_code,
       r.quantity,
       ROUND(s.net_revenue * r.quantity / s.quantity, 2)
FROM staging.stg_returns AS r
JOIN warehouse.fact_sales AS s ON s.sales_key = r.order_item_id
JOIN warehouse.dim_date AS d ON d.calendar_date = r.return_date;
