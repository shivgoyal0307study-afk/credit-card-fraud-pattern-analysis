-- ============================================================================
-- 03_velocity_and_fraud_queries.sql
-- Oracle SQL Analytical & Window Function Queries:
--   Q1: Cross-Midnight Sliding Velocity Checks (RANGE BETWEEN INTERVAL)
--   Q2: Impossible Geo-Velocity Travel Detection (LAG + Haversine)
--   Q3: Card Testing Micro-Probe & Cashout Sequence (LAG / LEAD)
--   Q4: Statistical Spend Outliers & Midnight High-Value CNP
--   Q5: Flagged vs. Labelled Fraud Precision, Recall, F1 Comparison
--   Q6: Midnight Edge-Case Window (23:30-00:30) Impact Audit
-- ============================================================================

-- ----------------------------------------------------------------------------
-- Q1: Cross-Midnight Sliding Velocity Check Using Oracle TIMESTAMP RANGE Window
--     Demonstrates seamless rollover from 23:55 to 00:05 across calendar days.
-- ----------------------------------------------------------------------------
WITH velocity_scan AS (
    SELECT
        t.transaction_id,
        t.card_id,
        t.txn_ts,
        t.amount,
        t.is_fraud,
        t.fraud_scenario,
        COUNT(*) OVER (
            PARTITION BY t.card_id
            ORDER BY t.txn_ts
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS rolling_10m_txns,
        SUM(t.amount) OVER (
            PARTITION BY t.card_id
            ORDER BY t.txn_ts
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS rolling_10m_spend,
        LAG(t.txn_ts) OVER (PARTITION BY t.card_id ORDER BY t.txn_ts) AS prev_txn_ts
    FROM FACT_TRANSACTIONS t
)
SELECT
    v.card_id,
    v.transaction_id,
    TO_CHAR(v.txn_ts, 'YYYY-MM-DD HH24:MI:SS') AS txn_timestamp,
    TO_CHAR(v.prev_txn_ts, 'YYYY-MM-DD HH24:MI:SS') AS prev_timestamp,
    v.rolling_10m_txns,
    v.rolling_10m_spend,
    v.amount,
    v.is_fraud,
    v.fraud_scenario
FROM velocity_scan v
WHERE v.rolling_10m_txns >= 3
  AND (
      EXTRACT(HOUR FROM v.txn_ts) = 23 AND EXTRACT(MINUTE FROM v.txn_ts) >= 50
      OR EXTRACT(HOUR FROM v.txn_ts) = 0 AND EXTRACT(MINUTE FROM v.txn_ts) <= 15
  )
ORDER BY v.card_id, v.txn_ts
FETCH FIRST 30 ROWS ONLY;


-- ----------------------------------------------------------------------------
-- Q2: Geo-Velocity Check — Detecting Physically Impossible Card Travel
-- ----------------------------------------------------------------------------
WITH geo_jumps AS (
    SELECT
        t.transaction_id,
        t.card_id,
        t.txn_ts,
        t.txn_city || ', ' || t.txn_country AS curr_location,
        LAG(t.txn_city || ', ' || t.txn_country) OVER (PARTITION BY t.card_id ORDER BY t.txn_ts) AS prev_location,
        t.dist_from_prev_km,
        t.mins_since_prev_txn,
        ROUND(t.dist_from_prev_km / NULLIF(t.mins_since_prev_txn / 60, 0), 1) AS implied_kmh,
        t.amount,
        t.is_fraud
    FROM FACT_TRANSACTIONS t
)
SELECT *
FROM geo_jumps
WHERE mins_since_prev_txn IS NOT NULL
  AND mins_since_prev_txn <= 60
  AND dist_from_prev_km > 500
ORDER BY implied_kmh DESC
FETCH FIRST 25 ROWS ONLY;


-- ----------------------------------------------------------------------------
-- Q3: Card Testing Sequence (<= $5 Micro-Probe Followed by >= $300 Spend in 15m)
-- ----------------------------------------------------------------------------
WITH card_testing AS (
    SELECT
        t.transaction_id,
        t.card_id,
        t.txn_ts,
        t.amount,
        LAG(t.transaction_id) OVER (PARTITION BY t.card_id ORDER BY t.txn_ts) AS prev_txn_id,
        LAG(t.amount)         OVER (PARTITION BY t.card_id ORDER BY t.txn_ts) AS prev_amount,
        LAG(t.txn_ts)         OVER (PARTITION BY t.card_id ORDER BY t.txn_ts) AS prev_ts,
        t.mins_since_prev_txn,
        t.is_card_not_present,
        t.is_fraud
    FROM FACT_TRANSACTIONS t
)
SELECT
    card_id,
    prev_txn_id   AS micro_probe_txn_id,
    prev_amount   AS micro_probe_amt,
    transaction_id AS cashout_txn_id,
    amount        AS cashout_amt,
    mins_since_prev_txn AS gap_minutes,
    is_fraud
FROM card_testing
WHERE amount >= 300
  AND is_card_not_present = 1
  AND prev_amount <= 5
  AND mins_since_prev_txn <= 15
ORDER BY gap_minutes ASC;


-- ----------------------------------------------------------------------------
-- Q4: Rolling 30-Day Cardholder Amount Z-Score Outliers
-- ----------------------------------------------------------------------------
WITH rolling_baseline AS (
    SELECT
        t.transaction_id,
        t.card_id,
        t.txn_ts,
        t.amount,
        AVG(t.amount) OVER (
            PARTITION BY t.card_id
            ORDER BY t.txn_ts
            RANGE BETWEEN INTERVAL '30' DAY PRECEDING AND INTERVAL '1' SECOND PRECEDING
        ) AS prior_30d_avg,
        STDDEV(t.amount) OVER (
            PARTITION BY t.card_id
            ORDER BY t.txn_ts
            RANGE BETWEEN INTERVAL '30' DAY PRECEDING AND INTERVAL '1' SECOND PRECEDING
        ) AS prior_30d_std,
        t.is_fraud
    FROM FACT_TRANSACTIONS t
)
SELECT
    transaction_id,
    card_id,
    TO_CHAR(txn_ts, 'YYYY-MM-DD HH24:MI:SS') AS txn_time,
    amount,
    ROUND(prior_30d_avg, 2) AS prior_30d_avg,
    ROUND((amount - prior_30d_avg) / NULLIF(GREATEST(prior_30d_std, 25), 0), 2) AS rolling_z_score,
    is_fraud
FROM rolling_baseline
WHERE prior_30d_avg IS NOT NULL
  AND (amount - prior_30d_avg) / NULLIF(GREATEST(prior_30d_std, 25), 0) >= 3.5
  AND amount >= 750
ORDER BY rolling_z_score DESC
FETCH FIRST 25 ROWS ONLY;


-- ----------------------------------------------------------------------------
-- Q5: Flagged vs. Labelled Fraud Comparison — Precision, Recall & F1-Score
-- ----------------------------------------------------------------------------
WITH rule_matrix AS (
    SELECT 'R1' AS rule_code, 'High-Amount Statistical Outlier' AS rule_name,
           rule_r1_amount_outlier AS flag, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R2', 'Cross-Midnight Rapid Velocity Burst',
           rule_r2_velocity_burst, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R3', 'Impossible Geo-Velocity (>500 km <=60m)',
           rule_r3_geo_velocity, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R4', 'Midnight High-Value CNP (High-Risk MCC)',
           rule_r4_midnight_cnp, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R5', 'Card Testing Micro-Probe & Cashout',
           rule_r5_card_testing, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'ANY_RULE', 'Combined Policy (>= 1 Rule Flagged)',
           is_flagged_any_rule, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'MULTI_RULE', 'High-Confidence Policy (>= 2 Rules)',
           is_flagged_multi_rule, is_fraud, amount FROM FACT_TRANSACTIONS
),
agg_counts AS (
    SELECT
        rule_code,
        rule_name,
        COUNT(*)                                          AS total_txns,
        SUM(is_fraud)                                     AS labelled_fraud,
        SUM(flag)                                         AS flagged_count,
        SUM(CASE WHEN flag = 1 AND is_fraud = 1 THEN 1 ELSE 0 END) AS tp,
        SUM(CASE WHEN flag = 1 AND is_fraud = 0 THEN 1 ELSE 0 END) AS fp,
        SUM(CASE WHEN flag = 0 AND is_fraud = 1 THEN 1 ELSE 0 END) AS fn,
        SUM(CASE WHEN flag = 0 AND is_fraud = 0 THEN 1 ELSE 0 END) AS tn,
        ROUND(SUM(CASE WHEN flag = 1 AND is_fraud = 1 THEN amount ELSE 0 END), 2) AS prevented_fraud_amt,
        ROUND(SUM(CASE WHEN flag = 0 AND is_fraud = 1 THEN amount ELSE 0 END), 2) AS missed_fraud_amt
    FROM rule_matrix
    GROUP BY rule_code, rule_name
)
SELECT
    rule_code,
    rule_name,
    flagged_count,
    labelled_fraud,
    tp,
    fp,
    fn,
    ROUND(tp / NULLIF(flagged_count, 0), 4)                              AS precision_score,
    ROUND(tp / NULLIF(labelled_fraud, 0), 4)                             AS recall_score,
    ROUND(2 * tp / NULLIF((2 * tp + fp + fn), 0), 4)                     AS f1_score,
    ROUND(fp / NULLIF(fp + tn, 0), 6)                                    AS false_positive_rate,
    prevented_fraud_amt,
    missed_fraud_amt
FROM agg_counts
ORDER BY CASE rule_code
    WHEN 'R1' THEN 1 WHEN 'R2' THEN 2 WHEN 'R3' THEN 3
    WHEN 'R4' THEN 4 WHEN 'R5' THEN 5 WHEN 'ANY_RULE' THEN 6 ELSE 7 END;


-- ----------------------------------------------------------------------------
-- Q6: Midnight Edge Window (23:30 - 00:30) vs Non-Midnight Fraud Rate Audit
-- ----------------------------------------------------------------------------
SELECT
    CASE WHEN is_midnight_edge_window = 1 THEN 'Midnight Edge (23:30-00:30)' ELSE 'Standard Hours' END AS time_segment,
    COUNT(*)                                       AS total_txns,
    SUM(is_fraud)                                  AS labelled_fraud,
    ROUND(SUM(is_fraud) * 100 / COUNT(*), 2)       AS fraud_rate_pct,
    SUM(is_flagged_any_rule)                       AS flagged_txns,
    SUM(CASE WHEN flag_outcome = 'TP' THEN 1 ELSE 0 END) AS true_positives,
    ROUND(
        SUM(CASE WHEN flag_outcome = 'TP' THEN 1 ELSE 0 END)
        / NULLIF(SUM(is_fraud), 0),
        4
    ) AS recall_in_segment
FROM FACT_TRANSACTIONS
GROUP BY CASE WHEN is_midnight_edge_window = 1 THEN 'Midnight Edge (23:30-00:30)' ELSE 'Standard Hours' END;
