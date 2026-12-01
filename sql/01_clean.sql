-- 01_clean.sql
-- Turns the raw Online Retail II transactions into two clean tables:
--   transactions_clean : real product purchases by known customers
--   returns            : cancelled/returned lines (kept for "return rate" features later)
--
-- Every rule below should match a row in docs/data_quality_log.md.

CREATE OR REPLACE TABLE transactions_clean AS
SELECT DISTINCT                                  -- rule 1: drop exact duplicate rows
    Invoice                      AS invoice,
    StockCode                    AS stock_code,
    TRIM(Description)            AS description,
    Quantity                     AS quantity,
    InvoiceDate                  AS invoice_date,
    Price                        AS unit_price,
    CAST(CustomerID AS INTEGER)  AS customer_id,
    Country                      AS country,
    Quantity * Price             AS revenue
FROM raw
WHERE CustomerID IS NOT NULL                     -- rule 2: we can't track churn without a customer ID
  AND Invoice NOT LIKE 'C%'                      -- rule 3: 'C' invoices are cancellations (moved to returns)
  AND Quantity > 0                               -- rule 4: no zero/negative quantities
  AND Price > 0                                  -- rule 5: no free or negative-price lines
  AND StockCode NOT IN (                         -- rule 6: fees and adjustments, not products
        'POST', 'DOT', 'M', 'C2', 'D', 'S', 'B', 'PADS', 'CRUK',
        'AMAZONFEE', 'm', 'BANK CHARGES', 'ADJUST', 'ADJUST2', 'TEST001', 'TEST002'
  );

CREATE OR REPLACE TABLE returns AS
SELECT DISTINCT
    Invoice                      AS invoice,
    StockCode                    AS stock_code,
    ABS(Quantity)                AS quantity_returned,
    InvoiceDate                  AS return_date,
    Price                        AS unit_price,
    CAST(CustomerID AS INTEGER)  AS customer_id,
    ABS(Quantity) * Price        AS revenue_returned
FROM raw
WHERE Invoice LIKE 'C%'
  AND CustomerID IS NOT NULL;
