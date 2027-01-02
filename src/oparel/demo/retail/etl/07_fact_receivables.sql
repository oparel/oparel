-- One row per invoice with what has been paid so far, in euro.

DELETE FROM warehouse.fact_receivables;
WITH paid AS (
    SELECT p.invoice_id, SUM(p.amount) AS amount
    FROM staging.stg_payments AS p
    GROUP BY p.invoice_id
)
INSERT INTO warehouse.fact_receivables
    (invoice_key, customer_no, issued_date_key, due_on, invoiced_eur, paid_eur)
SELECT i.invoice_id,
       i.customer_no,
       d.date_key,
       i.due_on,
       ROUND(i.gross_amount * r.rate_to_eur, 2),
       ROUND(COALESCE(paid.amount, 0) * r.rate_to_eur, 2)
FROM staging.stg_invoices AS i
JOIN staging.stg_exchange_rates AS r
    ON r.currency_code = i.currency_code AND r.rate_date = i.issued_on
JOIN warehouse.dim_date AS d ON d.calendar_date = i.issued_on
LEFT JOIN paid ON paid.invoice_id = i.invoice_id;
