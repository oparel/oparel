-- The tables the sales reports read.

DELETE FROM marts.sales_monthly;
INSERT INTO marts.sales_monthly
    (month, country, channel, orders, quantity, net_revenue, gross_margin)
SELECT d.month,
       c.country,
       s.channel,
       COUNT(DISTINCT s.order_id),
       SUM(s.quantity),
       ROUND(SUM(s.net_revenue), 2),
       ROUND(SUM(s.net_revenue - s.cost_of_goods), 2)
FROM warehouse.fact_sales AS s
JOIN warehouse.dim_date AS d ON d.date_key = s.date_key
JOIN warehouse.dim_customer AS c ON c.customer_key = s.customer_key
GROUP BY d.month, c.country, s.channel;

DELETE FROM marts.product_performance;
WITH returned AS (
    SELECT r.sales_key, SUM(r.returned_quantity) AS quantity
    FROM warehouse.fact_returns AS r
    GROUP BY r.sales_key
)
INSERT INTO marts.product_performance
    (month, sku, category, quantity, net_revenue, gross_margin, returned_quantity)
SELECT d.month,
       p.sku,
       p.category,
       SUM(s.quantity),
       ROUND(SUM(s.net_revenue), 2),
       ROUND(SUM(s.net_revenue - s.cost_of_goods), 2),
       SUM(COALESCE(returned.quantity, 0))
FROM warehouse.fact_sales AS s
JOIN warehouse.dim_date AS d ON d.date_key = s.date_key
JOIN warehouse.dim_product AS p ON p.product_key = s.product_key
LEFT JOIN returned ON returned.sales_key = s.sales_key
GROUP BY d.month, p.sku, p.category;

DELETE FROM marts.customer_value;
INSERT INTO marts.customer_value
    (customer_no, segment, country, first_order_on, last_order_on, orders, lifetime_revenue)
SELECT c.customer_no,
       c.segment,
       c.country,
       MIN(s.sold_on),
       MAX(s.sold_on),
       COUNT(DISTINCT s.order_id),
       ROUND(SUM(s.net_revenue), 2)
FROM warehouse.fact_sales AS s
JOIN warehouse.dim_customer AS c ON c.customer_key = s.customer_key
GROUP BY c.customer_no, c.segment, c.country;
