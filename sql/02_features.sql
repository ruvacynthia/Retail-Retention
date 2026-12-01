-- 02_features.sql
-- Builds one row per customer for a single snapshot ("cutoff") date.
--   Features : use ONLY data from the LOOKBACK window before the cutoff (no peeking into the future)
--   Label    : churned = 1 if the customer makes NO purchase in the HORIZON window after the cutoff
--
-- Parameters (filled in from Python): $cutoff, $lookback_days, $horizon_days

WITH params AS (
    SELECT CAST($cutoff AS TIMESTAMP)                                   AS cutoff,
           CAST($cutoff AS TIMESTAMP) - TO_DAYS(CAST($lookback_days AS INTEGER)) AS lookback_start,
           CAST($cutoff AS TIMESTAMP) + TO_DAYS(CAST($horizon_days AS INTEGER))  AS horizon_end
),

-- Purchases in the lookback window, one row per invoice (an "order")
orders AS (
    SELECT t.customer_id,
           t.invoice,
           MIN(t.invoice_date)        AS order_date,
           SUM(t.revenue)             AS order_revenue,
           SUM(t.quantity)            AS order_items,
           ANY_VALUE(t.country)       AS country
    FROM transactions_clean t, params p
    WHERE t.invoice_date >= p.lookback_start
      AND t.invoice_date <  p.cutoff
    GROUP BY t.customer_id, t.invoice
),

-- Core behavior features per customer
behavior AS (
    SELECT o.customer_id,
           DATE_DIFF('day', MAX(o.order_date), p.cutoff)             AS recency_days,
           DATE_DIFF('day', MIN(o.order_date), p.cutoff)             AS tenure_days,
           COUNT(*)                                                   AS frequency,
           SUM(o.order_revenue)                                       AS monetary,
           AVG(o.order_revenue)                                       AS avg_order_value,
           AVG(o.order_items)                                         AS avg_items_per_order,
           COUNT(DISTINCT DATE_TRUNC('month', o.order_date))          AS active_months,
           SUM(CASE WHEN o.order_date >= p.cutoff - INTERVAL 90 DAY
                    THEN o.order_revenue ELSE 0 END)                  AS revenue_last_90d,
           SUM(CASE WHEN o.order_date >= p.cutoff - INTERVAL 180 DAY
                     AND o.order_date <  p.cutoff - INTERVAL 90 DAY
                    THEN o.order_revenue ELSE 0 END)                  AS revenue_prev_90d,
           MODE(o.country)                                            AS country
    FROM orders o, params p
    GROUP BY o.customer_id, p.cutoff
),

-- How many different products each customer bought
variety AS (
    SELECT t.customer_id, COUNT(DISTINCT t.stock_code) AS distinct_products
    FROM transactions_clean t, params p
    WHERE t.invoice_date >= p.lookback_start AND t.invoice_date < p.cutoff
    GROUP BY t.customer_id
),

-- Returns in the same lookback window
returns_lb AS (
    SELECT r.customer_id,
           COUNT(DISTINCT r.invoice) AS return_invoices,
           SUM(r.revenue_returned)   AS revenue_returned
    FROM returns r, params p
    WHERE r.return_date >= p.lookback_start AND r.return_date < p.cutoff
    GROUP BY r.customer_id
),

-- Did the customer buy again in the horizon window? (this is the LABEL)
future AS (
    SELECT DISTINCT t.customer_id
    FROM transactions_clean t, params p
    WHERE t.invoice_date >= p.cutoff
      AND t.invoice_date <  p.horizon_end
)

SELECT b.customer_id,
       b.recency_days,
       b.tenure_days,
       b.frequency,
       ROUND(b.monetary, 2)                                        AS monetary,
       ROUND(b.avg_order_value, 2)                                 AS avg_order_value,
       ROUND(b.avg_items_per_order, 1)                             AS avg_items_per_order,
       b.active_months,
       CASE WHEN b.frequency > 1
            THEN ROUND((b.tenure_days - b.recency_days) / (b.frequency - 1.0), 1)
       END                                                         AS avg_days_between_orders,
       ROUND(b.revenue_last_90d, 2)                                AS revenue_last_90d,
       ROUND(b.revenue_prev_90d, 2)                                AS revenue_prev_90d,
       v.distinct_products,
       COALESCE(r.return_invoices, 0)                              AS return_invoices,
       ROUND(COALESCE(r.revenue_returned, 0) / NULLIF(b.monetary, 0), 4) AS return_rate,
       CASE WHEN b.country = 'United Kingdom' THEN 1 ELSE 0 END    AS is_uk,
       CASE WHEN f.customer_id IS NULL THEN 1 ELSE 0 END           AS churned
FROM behavior b
LEFT JOIN variety    v ON v.customer_id = b.customer_id
LEFT JOIN returns_lb r ON r.customer_id = b.customer_id
LEFT JOIN future     f ON f.customer_id = b.customer_id
ORDER BY b.customer_id;
