-- Copies invoices, payments and the daily exchange rates.

DELETE FROM staging.stg_invoices;
INSERT INTO staging.stg_invoices
    (invoice_id, order_id, customer_no, issued_on, due_on, gross_amount, currency_code)
SELECT i.invoice_id, i.order_id, i.customer_no, i.issued_on, i.due_on,
       i.net_amount + i.tax_amount, i.currency_code
FROM finance.invoices AS i;

DELETE FROM staging.stg_payments;
INSERT INTO staging.stg_payments (payment_id, invoice_id, paid_on, amount)
SELECT p.payment_id, p.invoice_id, p.paid_on, p.amount
FROM finance.payments AS p;

DELETE FROM staging.stg_exchange_rates;
INSERT INTO staging.stg_exchange_rates (currency_code, rate_date, rate_to_eur)
SELECT r.currency_code, r.rate_date, r.rate_to_eur
FROM finance.exchange_rates AS r;
