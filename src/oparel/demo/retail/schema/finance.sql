CREATE TABLE accounts (
    account_no TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL
);

CREATE TABLE invoices (
    invoice_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    customer_no TEXT NOT NULL,
    issued_on DATE NOT NULL,
    due_on DATE NOT NULL,
    net_amount NUMERIC NOT NULL,
    tax_amount NUMERIC NOT NULL,
    currency_code TEXT NOT NULL
);

CREATE TABLE payments (
    payment_id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices (invoice_id),
    paid_on DATE NOT NULL,
    amount NUMERIC NOT NULL,
    method TEXT NOT NULL
);

CREATE TABLE credit_notes (
    credit_note_id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES invoices (invoice_id),
    issued_on DATE NOT NULL,
    net_amount NUMERIC NOT NULL
);

CREATE TABLE exchange_rates (
    currency_code TEXT NOT NULL,
    rate_date DATE NOT NULL,
    rate_to_eur NUMERIC NOT NULL,
    PRIMARY KEY (currency_code, rate_date)
);

CREATE TABLE ledger_entries (
    entry_id INTEGER PRIMARY KEY,
    account_no TEXT NOT NULL REFERENCES accounts (account_no),
    posted_on DATE NOT NULL,
    debit NUMERIC NOT NULL,
    credit NUMERIC NOT NULL,
    document_ref TEXT NOT NULL
);

CREATE TABLE budgets (
    budget_month TEXT NOT NULL,
    country_code TEXT NOT NULL,
    net_revenue_eur NUMERIC NOT NULL,
    PRIMARY KEY (budget_month, country_code)
);
