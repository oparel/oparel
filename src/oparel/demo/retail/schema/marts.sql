CREATE TABLE sales_monthly (
    month TEXT NOT NULL,
    country TEXT NOT NULL,
    channel TEXT NOT NULL,
    orders INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    net_revenue NUMERIC NOT NULL,
    gross_margin NUMERIC NOT NULL,
    PRIMARY KEY (month, country, channel)
);

CREATE TABLE product_performance (
    month TEXT NOT NULL,
    sku TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity INTEGER NOT NULL,
    net_revenue NUMERIC NOT NULL,
    gross_margin NUMERIC NOT NULL,
    returned_quantity INTEGER NOT NULL,
    PRIMARY KEY (month, sku)
);

CREATE TABLE customer_value (
    customer_no TEXT PRIMARY KEY,
    segment TEXT NOT NULL,
    country TEXT NOT NULL,
    first_order_on DATE NOT NULL,
    last_order_on DATE NOT NULL,
    orders INTEGER NOT NULL,
    lifetime_revenue NUMERIC NOT NULL
);

CREATE TABLE open_receivables (
    customer_no TEXT PRIMARY KEY,
    country TEXT NOT NULL,
    open_amount NUMERIC NOT NULL,
    overdue_amount NUMERIC NOT NULL,
    oldest_due_on DATE NOT NULL
);

CREATE TABLE supplier_performance (
    supplier_name TEXT NOT NULL,
    quarter TEXT NOT NULL,
    purchase_value NUMERIC NOT NULL,
    fill_rate NUMERIC NOT NULL,
    late_lines INTEGER NOT NULL,
    PRIMARY KEY (supplier_name, quarter)
);

CREATE TABLE stock_cover (
    sku TEXT PRIMARY KEY,
    available_quantity INTEGER NOT NULL,
    stock_value NUMERIC NOT NULL,
    sold_last_90_days INTEGER NOT NULL,
    days_of_cover INTEGER
);
