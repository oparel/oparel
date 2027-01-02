CREATE TABLE countries (
    country_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    currency_code TEXT NOT NULL,
    vat_rate NUMERIC NOT NULL
);

CREATE TABLE customers (
    customer_id INTEGER PRIMARY KEY,
    customer_no TEXT NOT NULL UNIQUE,
    segment TEXT NOT NULL,
    country_code TEXT NOT NULL REFERENCES countries (country_code),
    registered_on DATE NOT NULL,
    newsletter INTEGER NOT NULL
);

CREATE TABLE addresses (
    address_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (customer_id),
    kind TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    country_code TEXT NOT NULL REFERENCES countries (country_code)
);

CREATE TABLE categories (
    category_id INTEGER PRIMARY KEY,
    parent_id INTEGER REFERENCES categories (category_id),
    name TEXT NOT NULL
);

CREATE TABLE products (
    product_id INTEGER PRIMARY KEY,
    sku TEXT NOT NULL UNIQUE,
    category_id INTEGER NOT NULL REFERENCES categories (category_id),
    name TEXT NOT NULL,
    list_price NUMERIC NOT NULL,
    active INTEGER NOT NULL
);

CREATE TABLE promotions (
    promotion_id INTEGER PRIMARY KEY,
    code TEXT NOT NULL,
    discount_rate NUMERIC NOT NULL,
    starts_on DATE NOT NULL,
    ends_on DATE NOT NULL
);

CREATE TABLE orders (
    order_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers (customer_id),
    promotion_id INTEGER REFERENCES promotions (promotion_id),
    ordered_on DATE NOT NULL,
    channel TEXT NOT NULL,
    status TEXT NOT NULL,
    currency_code TEXT NOT NULL
);

CREATE TABLE order_items (
    order_item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (order_id),
    product_id INTEGER NOT NULL REFERENCES products (product_id),
    quantity INTEGER NOT NULL,
    unit_price NUMERIC NOT NULL,
    discount_amount NUMERIC NOT NULL
);

CREATE TABLE returns (
    return_id INTEGER PRIMARY KEY,
    order_item_id INTEGER NOT NULL REFERENCES order_items (order_item_id),
    returned_on DATE NOT NULL,
    quantity INTEGER NOT NULL,
    reason_code TEXT NOT NULL
);

CREATE TABLE shipments (
    shipment_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders (order_id),
    carrier TEXT NOT NULL,
    shipped_on DATE NOT NULL,
    delivered_on DATE
);

CREATE TABLE reviews (
    review_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products (product_id),
    customer_id INTEGER NOT NULL REFERENCES customers (customer_id),
    rating INTEGER NOT NULL,
    written_on DATE NOT NULL
);
