CREATE TABLE dim_date (
    date_key INTEGER PRIMARY KEY,
    calendar_date DATE NOT NULL,
    month TEXT NOT NULL,
    quarter TEXT NOT NULL,
    year INTEGER NOT NULL
);

CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY,
    customer_no TEXT NOT NULL,
    segment TEXT NOT NULL,
    country TEXT NOT NULL,
    customer_since DATE NOT NULL
);

CREATE TABLE dim_product (
    product_key INTEGER PRIMARY KEY,
    sku TEXT NOT NULL,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    list_price NUMERIC NOT NULL,
    standard_cost NUMERIC NOT NULL
);

CREATE TABLE dim_supplier (
    supplier_key TEXT PRIMARY KEY,
    supplier_name TEXT NOT NULL,
    country TEXT NOT NULL,
    payment_days INTEGER NOT NULL
);

CREATE TABLE fact_sales (
    sales_key INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    date_key INTEGER NOT NULL REFERENCES dim_date (date_key),
    customer_key INTEGER NOT NULL REFERENCES dim_customer (customer_key),
    product_key INTEGER NOT NULL REFERENCES dim_product (product_key),
    channel TEXT NOT NULL,
    sold_on DATE NOT NULL,
    quantity INTEGER NOT NULL,
    net_revenue NUMERIC NOT NULL,
    cost_of_goods NUMERIC NOT NULL
);

CREATE TABLE fact_returns (
    return_key INTEGER PRIMARY KEY,
    sales_key INTEGER NOT NULL REFERENCES fact_sales (sales_key),
    date_key INTEGER NOT NULL REFERENCES dim_date (date_key),
    product_key INTEGER NOT NULL REFERENCES dim_product (product_key),
    reason_code TEXT NOT NULL,
    returned_quantity INTEGER NOT NULL,
    returned_revenue NUMERIC NOT NULL
);

CREATE TABLE fact_receivables (
    invoice_key INTEGER PRIMARY KEY,
    customer_no TEXT NOT NULL,
    issued_date_key INTEGER NOT NULL REFERENCES dim_date (date_key),
    due_on DATE NOT NULL,
    invoiced_eur NUMERIC NOT NULL,
    paid_eur NUMERIC NOT NULL
);

CREATE TABLE fact_purchases (
    purchase_no TEXT NOT NULL,
    line_no INTEGER NOT NULL,
    supplier_key TEXT NOT NULL REFERENCES dim_supplier (supplier_key),
    product_key INTEGER NOT NULL REFERENCES dim_product (product_key),
    ordered_date_key INTEGER NOT NULL REFERENCES dim_date (date_key),
    ordered_quantity INTEGER NOT NULL,
    received_quantity INTEGER NOT NULL,
    purchase_value NUMERIC NOT NULL,
    days_late INTEGER,
    PRIMARY KEY (purchase_no, line_no)
);

CREATE TABLE fact_stock (
    product_key INTEGER NOT NULL REFERENCES dim_product (product_key),
    site_code TEXT NOT NULL,
    date_key INTEGER NOT NULL REFERENCES dim_date (date_key),
    available_quantity INTEGER NOT NULL,
    stock_value NUMERIC NOT NULL,
    PRIMARY KEY (product_key, site_code, date_key)
);
