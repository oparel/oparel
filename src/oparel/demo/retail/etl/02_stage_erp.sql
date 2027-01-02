-- Copies articles, suppliers, purchasing and stock from the ERP under readable names.

DELETE FROM staging.stg_articles;
INSERT INTO staging.stg_articles (article_no, standard_cost, article_group)
SELECT a.ART_NO, a.STD_PRC, g.GRP_TXT
FROM erp.ART_MST AS a
JOIN erp.ART_GRP AS g ON g.GRP_CD = a.GRP_CD
WHERE a.DEL_FLG = 0;

DELETE FROM staging.stg_suppliers;
INSERT INTO staging.stg_suppliers (supplier_no, name, country_code, payment_days)
SELECT l.LIF_NO, l.NAM_1, l.LND_CD, l.PAY_TRM
FROM erp.LIF_MST AS l;

DELETE FROM staging.stg_purchase_lines;
INSERT INTO staging.stg_purchase_lines
    (purchase_no, line_no, supplier_no, article_no, ordered_on, promised_on, quantity, net_price)
SELECT h.BST_NO, p.POS_NR, h.LIF_NO, p.ART_NO, h.BST_DT, p.LFD_DT, p.MNG, p.NET_PRC
FROM erp.BST_HDR AS h
JOIN erp.BST_POS AS p ON p.BST_NO = h.BST_NO
WHERE h.STS <> 'X';

DELETE FROM staging.stg_receipts;
INSERT INTO staging.stg_receipts
    (receipt_no, purchase_no, line_no, site_code, received_on, quantity)
SELECT w.WE_NO, w.BST_NO, w.POS_NR, w.LAG_CD, w.BUC_DT, w.MNG
FROM erp.WE_BUC AS w;

DELETE FROM staging.stg_stock;
INSERT INTO staging.stg_stock
    (article_no, site_code, stock_date, quantity_on_hand, quantity_reserved)
SELECT s.ART_NO, s.LAG_CD, s.STD_DT, s.BST_MNG, s.RES_MNG
FROM erp.LAG_BST AS s;
