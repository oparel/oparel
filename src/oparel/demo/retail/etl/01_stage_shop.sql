-- Copies the web shop into the staging area, once per night.

DELETE FROM staging.stg_countries;
INSERT INTO staging.stg_countries (country_code, name, currency_code, vat_rate)
SELECT c.country_code, c.name, c.currency_code, c.vat_rate
FROM shop.countries AS c;

DELETE FROM staging.stg_customers;
INSERT INTO staging.stg_customers (customer_id, customer_no, segment, country_code, registered_on)
SELECT c.customer_id, c.customer_no, c.segment, c.country_code, c.registered_on
FROM shop.customers AS c;

DELETE FROM staging.stg_categories;
INSERT INTO staging.stg_categories (category_id, parent_id, name)
SELECT c.category_id, c.parent_id, c.name
FROM shop.categories AS c;

DELETE FROM staging.stg_products;
INSERT INTO staging.stg_products (product_id, sku, category_id, name, list_price)
SELECT p.product_id, p.sku, p.category_id, p.name, p.list_price
FROM shop.products AS p;

DELETE FROM staging.stg_orders;
INSERT INTO staging.stg_orders (order_id, customer_id, order_date, channel, status, currency_code)
SELECT o.order_id, o.customer_id, o.ordered_on, o.channel, o.status, o.currency_code
FROM shop.orders AS o;

DELETE FROM staging.stg_order_items;
INSERT INTO staging.stg_order_items
    (order_item_id, order_id, product_id, quantity, unit_price, discount_amount)
SELECT i.order_item_id, i.order_id, i.product_id, i.quantity, i.unit_price, i.discount_amount
FROM shop.order_items AS i;

DELETE FROM staging.stg_returns;
INSERT INTO staging.stg_returns (return_id, order_item_id, return_date, quantity, reason_code)
SELECT r.return_id, r.order_item_id, r.returned_on, r.quantity, r.reason_code
FROM shop.returns AS r;
