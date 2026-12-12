-- ============================================================================
-- 04_views_for_powerbi.sql
-- Curated Oracle SQL Reporting Views for Power BI Import / DirectQuery
-- ============================================================================

-- 1. Denormalized Transaction Fact View for Power BI Slicers & KPI Cards
CREATE OR REPLACE VIEW VW_PBI_TRANSACTION_FACT AS
SELECT
    f.transaction_id,
    f.date_key,
    d.date_iso,
    d.year_num,
    d.quarter_num,
    d.month_num,
    d.month_name,
    d.day_name,
    d.is_weekend,
    f.txn_ts,
    f.txn_hour,
    f.card_id,
    c.customer_id,
    c.card_tier,
    c.credit_limit,
    c.home_city,
    c.home_country,
    f.merchant_id,
    m.merchant_name,
    m.mcc_code,
    m.merchant_category,
    m.merchant_city,
    m.merchant_country,
    m.is_high_risk_mcc,
    f.amount,
    f.channel,
    f.is_card_not_present,
    f.is_midnight_edge_window,
    f.was_midnight_24h_fixed,
    f.txn_count_10m,
    f.txn_count_1h,
    f.amt_sum_1h,
    f.dist_from_prev_km,
    f.mins_since_prev_txn,
    f.amount_zscore_card,
    f.rules_triggered_count,
    f.is_flagged_any_rule,
    f.is_flagged_multi_rule,
    f.fraud_risk_score,
    f.triggered_rules_label,
    f.is_fraud,
    f.fraud_scenario,
    f.flag_outcome
FROM FACT_TRANSACTIONS f
JOIN DIM_DATE       d ON f.date_key    = d.date_key
JOIN DIM_CARDHOLDER c ON f.card_id     = c.card_id
JOIN DIM_MERCHANT   m ON f.merchant_id = m.merchant_id;


-- 2. Flagged & Missed-Fraud Investigation View (Power BI Drill-Down Table)
CREATE OR REPLACE VIEW VW_PBI_FLAGGED_TRANSACTIONS AS
SELECT
    v.*,
    CASE
        WHEN v.fraud_risk_score >= 70 THEN 'CRITICAL (Auto-Block)'
        WHEN v.fraud_risk_score >= 40 THEN 'HIGH (Analyst Review)'
        WHEN v.fraud_risk_score >  0  THEN 'MEDIUM (2FA Step-Up)'
        ELSE 'UNFLAGGED'
    END AS alert_triage_tier
FROM VW_PBI_TRANSACTION_FACT v
WHERE v.is_flagged_any_rule = 1
   OR v.is_fraud = 1;


-- 3. Rule-Level Precision, Recall & Financial Impact View
CREATE OR REPLACE VIEW VW_PBI_RULE_PERFORMANCE AS
WITH rule_union AS (
    SELECT 'R1' AS rule_code, rule_r1_amount_outlier AS is_flagged, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R2', rule_r2_velocity_burst, is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R3', rule_r3_geo_velocity,   is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R4', rule_r4_midnight_cnp,   is_fraud, amount FROM FACT_TRANSACTIONS
    UNION ALL
    SELECT 'R5', rule_r5_card_testing,   is_fraud, amount FROM FACT_TRANSACTIONS
)
SELECT
    r.rule_id,
    u.rule_code,
    r.rule_name,
    r.severity,
    r.weight_score,
    COUNT(*)                                                                  AS total_transactions,
    SUM(u.is_fraud)                                                           AS labelled_fraud_count,
    SUM(u.is_flagged)                                                         AS flagged_count,
    SUM(CASE WHEN u.is_flagged = 1 AND u.is_fraud = 1 THEN 1 ELSE 0 END)      AS true_positives,
    SUM(CASE WHEN u.is_flagged = 1 AND u.is_fraud = 0 THEN 1 ELSE 0 END)      AS false_positives,
    SUM(CASE WHEN u.is_flagged = 0 AND u.is_fraud = 1 THEN 1 ELSE 0 END)      AS false_negatives,
    ROUND(
        SUM(CASE WHEN u.is_flagged = 1 AND u.is_fraud = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(u.is_flagged), 0),
        4
    ) AS precision_score,
    ROUND(
        SUM(CASE WHEN u.is_flagged = 1 AND u.is_fraud = 1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(u.is_fraud), 0),
        4
    ) AS recall_score,
    ROUND(
        SUM(CASE WHEN u.is_flagged = 1 AND u.is_fraud = 1 THEN u.amount ELSE 0 END),
        2
    ) AS prevented_fraud_amount
FROM rule_union u
JOIN DIM_FRAUD_RULE r ON u.rule_code = r.rule_code
GROUP BY r.rule_id, u.rule_code, r.rule_name, r.severity, r.weight_score;


-- 4. Daily KPI Trend View
CREATE OR REPLACE VIEW VW_PBI_DAILY_KPI_TREND AS
SELECT
    d.date_key,
    d.date_iso,
    d.month_name,
    d.day_name,
    COUNT(*)                                                                  AS total_txns,
    SUM(f.amount)                                                             AS total_volume,
    SUM(f.is_flagged_any_rule)                                                AS flagged_count,
    SUM(f.is_fraud)                                                           AS labelled_fraud_count,
    SUM(CASE WHEN f.flag_outcome = 'TP' THEN 1 ELSE 0 END)                    AS true_positives,
    SUM(CASE WHEN f.flag_outcome = 'FP' THEN 1 ELSE 0 END)                    AS false_positives,
    ROUND(SUM(f.is_fraud) * 100 / COUNT(*), 3)                                AS fraud_rate_pct
FROM FACT_TRANSACTIONS f
JOIN DIM_DATE d ON f.date_key = d.date_key
GROUP BY d.date_key, d.date_iso, d.month_name, d.day_name;


-- 5. Hourly & Midnight Risk Profile View
CREATE OR REPLACE VIEW VW_PBI_HOURLY_MIDNIGHT_PROFILE AS
SELECT
    txn_hour,
    CASE
        WHEN txn_hour IN (23, 0, 1, 2, 3, 4) THEN 'Late-Night & Midnight Risk Window'
        ELSE 'Daytime / Evening'
    END AS hour_band,
    COUNT(*)                                                                  AS total_txns,
    SUM(is_fraud)                                                             AS labelled_fraud_count,
    SUM(is_flagged_any_rule)                                                  AS flagged_count,
    ROUND(SUM(is_fraud) * 100 / COUNT(*), 3)                                  AS fraud_rate_pct,
    ROUND(AVG(fraud_risk_score), 2)                                           AS avg_risk_score
FROM FACT_TRANSACTIONS
GROUP BY
    txn_hour,
    CASE
        WHEN txn_hour IN (23, 0, 1, 2, 3, 4) THEN 'Late-Night & Midnight Risk Window'
        ELSE 'Daytime / Evening'
    END;
