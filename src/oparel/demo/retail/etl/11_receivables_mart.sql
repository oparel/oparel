-- What customers still owe, and how much of it is overdue.

DELETE FROM marts.open_receivables;
INSERT INTO marts.open_receivables
    (customer_no, country, open_amount, overdue_amount, oldest_due_on)
SELECT f.customer_no,
       c.country,
       ROUND(SUM(f.invoiced_eur - f.paid_eur), 2),
       ROUND(SUM(CASE WHEN f.due_on < '2026-11-30' THEN f.invoiced_eur - f.paid_eur ELSE 0 END), 2),
       MIN(f.due_on)
FROM warehouse.fact_receivables AS f
JOIN warehouse.dim_customer AS c ON c.customer_no = f.customer_no
WHERE f.paid_eur < f.invoiced_eur
GROUP BY f.customer_no, c.country;
