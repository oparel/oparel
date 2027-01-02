-- One row per order line, converted to euro with the rate of the order day.

DELETE FROM warehouse.fact_sales;
INSERT INTO warehouse.fact_sales
    (sales_key, order_id, date_key, customer_key, product_key, channel, sold_on, quantity,
     net_revenue, cost_of_goods)
SELECT i.order_item_id,
       o.order_id,
       d.date_key,
       o.customer_id,
       i.product_id,
       o.channel,
       o.order_date,
       i.quantity,
       ROUND((i.quantity * i.unit_price - i.discount_amount) * r.rate_to_eur, 2),
       ROUND(i.quantity * p.standard_cost, 2)
FROM staging.stg_order_items AS i
JOIN staging.stg_orders AS o ON o.order_id = i.order_id
JOIN staging.stg_exchange_rates AS r
    ON r.currency_code = o.currency_code AND r.rate_date = o.order_date
JOIN warehouse.dim_date AS d ON d.calendar_date = o.order_date
JOIN warehouse.dim_product AS p ON p.product_key = i.product_id
WHERE o.status <> 'cancelled';
