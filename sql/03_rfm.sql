-- 03_rfm.sql
-- Scores every customer 1-5 on Recency, Frequency and Monetary value, then names a segment.
-- Input : a table called `features` (one row per customer, from 02_features.sql)
-- 5 = best. Scores are relative: a 5 means "top 20% of customers in this snapshot".

WITH scored AS (
    SELECT *,
           -- Recency: FEWER days since last order is better, so sort descending
           NTILE(5) OVER (ORDER BY recency_days DESC) AS r_score,
           -- Frequency: many customers have exactly 1 order (ties), so NTILE would split
           -- identical customers into different scores. Fixed bins keep it fair.
           CASE WHEN frequency = 1  THEN 1
                WHEN frequency = 2  THEN 2
                WHEN frequency <= 4 THEN 3
                WHEN frequency <= 9 THEN 4
                ELSE 5 END                       AS f_score,
           -- Monetary: more spend is better
           NTILE(5) OVER (ORDER BY monetary)     AS m_score
    FROM features
)
SELECT *,
       CAST(r_score AS VARCHAR) || CAST(f_score AS VARCHAR) || CAST(m_score AS VARCHAR) AS rfm_code,
       -- Segments use R and F (behavior). M is used later to rank value inside each segment.
       -- Order matters: the first rule that matches wins.
       CASE WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 3 THEN 'Loyal'
            WHEN r_score >= 4 AND f_score =  1 THEN 'New Customers'
            WHEN r_score >= 3                  THEN 'Potential Loyalists'
            WHEN f_score >= 3                  THEN 'At Risk'
            WHEN r_score =  2                  THEN 'Hibernating'
            ELSE 'Lost' END                       AS segment
FROM scored
ORDER BY customer_id;
