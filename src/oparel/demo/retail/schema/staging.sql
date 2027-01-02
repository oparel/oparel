CREATE TABLE stg_countries (country_code TEXT, name TEXT, currency_code TEXT, vat_rate NUMERIC);
CREATE TABLE stg_customers (
    customer_id INTEGER, customer_no TEXT, segment TEXT, country_code TEXT, registered_on DATE
);
CREATE TABLE stg_categories (category_id INTEGER, parent_id INTEGER, name TEXT);
CREATE TABLE stg_products (
    product_id INTEGER, sku TEXT, category_id INTEGER, name TEXT, list_price NUMERIC
);
CREATE TABLE stg_orders (
    order_id INTEGER, customer_id INTEGER, order_date DATE, channel TEXT, status TEXT,
    currency_code TEXT
);
CREATE TABLE stg_order_items (
    order_item_id INTEGER, order_id INTEGER, product_id INTEGER, quantity INTEGER,
    unit_price NUMERIC, discount_amount NUMERIC
);
CREATE TABLE stg_returns (
    return_id INTEGER, order_item_id INTEGER, return_date DATE, quantity INTEGER, reason_code TEXT
);
CREATE TABLE stg_articles (article_no TEXT, standard_cost NUMERIC, article_group TEXT);
CREATE TABLE stg_suppliers (supplier_no TEXT, name TEXT, country_code TEXT, payment_days INTEGER);
CREATE TABLE stg_purchase_lines (
    purchase_no TEXT, line_no INTEGER, supplier_no TEXT, article_no TEXT, ordered_on DATE,
    promised_on DATE, quantity INTEGER, net_price NUMERIC
);
CREATE TABLE stg_receipts (
    receipt_no TEXT, purchase_no TEXT, line_no INTEGER, site_code TEXT, received_on DATE,
    quantity INTEGER
);
CREATE TABLE stg_stock (
    article_no TEXT, site_code TEXT, stock_date DATE, quantity_on_hand INTEGER,
    quantity_reserved INTEGER
);
CREATE TABLE stg_invoices (
    invoice_id INTEGER, order_id INTEGER, customer_no TEXT, issued_on DATE, due_on DATE,
    gross_amount NUMERIC, currency_code TEXT
);
CREATE TABLE stg_payments (payment_id INTEGER, invoice_id INTEGER, paid_on DATE, amount NUMERIC);
CREATE TABLE stg_exchange_rates (currency_code TEXT, rate_date DATE, rate_to_eur NUMERIC);
