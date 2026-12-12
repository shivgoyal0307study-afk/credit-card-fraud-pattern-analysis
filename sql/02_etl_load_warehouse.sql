-- ============================================================================
-- 02_etl_load_warehouse.sql
-- Oracle SQL ETL Pipeline:
--   1. Normalizes '24:00:00' midnight rollover timestamps safely
--   2. Filters missing/non-positive amounts & standardizes channels
--   3. Deduplicates exact transaction_id duplicates & near-duplicate double-taps
--   4. Populates DIM_DATE and FACT_TRANSACTIONS with Oracle Window Functions
--   5. Evaluates 5 Fraud Rules (R1-R5) in pure Oracle SQL & populates FACT_FRAUD_FLAGS
--   6. Records Data Quality Audit counts in DQ_AUDIT_LOG
-- ============================================================================

SET DEFINE OFF;

-- Step 1: Log raw counts before remediation
INSERT INTO DQ_AUDIT_LOG (metric_name, metric_value, notes)
SELECT 'RAW_ROW_COUNT', COUNT(*), 'Total rows landed in STG_RAW_TRANSACTIONS'
FROM STG_RAW_TRANSACTIONS;

INSERT INTO DQ_AUDIT_LOG (metric_name, metric_value, notes)
SELECT 'MIDNIGHT_24H_FIXED',
       COUNT(*),
       'Rows with invalid 24:00:00 timestamp rolled forward to next day 00:00:00'
FROM STG_RAW_TRANSACTIONS
WHERE SUBSTR(TRIM(txn_timestamp_raw), -8) = '24:00:00';

INSERT INTO DQ_AUDIT_LOG (metric_name, metric_value, notes)
SELECT 'INVALID_AMOUNTS_DROPPED',
       COUNT(*),
       'Rows excluded due to NULL or <= 0 transaction amount'
FROM STG_RAW_TRANSACTIONS
WHERE amount IS NULL OR amount <= 0;

-- Step 2: Populate DIM_DATE from cleaned timestamps (90-day coverage + rollover day)
MERGE INTO DIM_DATE tgt
USING (
    SELECT DISTINCT
        TO_NUMBER(TO_CHAR(TRUNC(norm_ts), 'YYYYMMDD')) AS date_key,
        TRUNC(norm_ts)                                 AS date_iso,
        TO_NUMBER(TO_CHAR(norm_ts, 'YYYY'))            AS year_num,
        TO_NUMBER(TO_CHAR(norm_ts, 'Q'))               AS quarter_num,
        TO_NUMBER(TO_CHAR(norm_ts, 'MM'))              AS month_num,
        TO_CHAR(norm_ts, 'Mon', 'NLS_DATE_LANGUAGE=ENGLISH') AS month_name,
        TO_NUMBER(TO_CHAR(norm_ts, 'D'))               AS day_of_week,
        TO_CHAR(norm_ts, 'Dy',  'NLS_DATE_LANGUAGE=ENGLISH') AS day_name,
        CASE WHEN TO_CHAR(norm_ts, 'Dy', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('Sat', 'Sun') THEN 1 ELSE 0 END AS is_weekend
    FROM (
        SELECT
            CASE
                WHEN SUBSTR(TRIM(txn_timestamp_raw), -8) = '24:00:00' THEN
                    TO_TIMESTAMP(SUBSTR(TRIM(txn_timestamp_raw), 1, 10) || ' 00:00:00', 'YYYY-MM-DD HH24:MI:SS') + INTERVAL '1' DAY
                ELSE
                    TO_TIMESTAMP(TRIM(txn_timestamp_raw), 'YYYY-MM-DD HH24:MI:SS')
            END AS norm_ts
        FROM STG_RAW_TRANSACTIONS
        WHERE amount IS NOT NULL AND amount > 0
    )
) src
ON (tgt.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, date_iso, year_num, quarter_num, month_num, month_name, day_of_week, day_name, is_weekend)
    VALUES (src.date_key, src.date_iso, src.year_num, src.quarter_num, src.month_num, src.month_name, src.day_of_week, src.day_name, src.is_weekend);

-- Step 3: Clean, Deduplicate, Engineer Window Features & Score Rules R1-R5 into FACT_TRANSACTIONS
DELETE FROM FACT_FRAUD_FLAGS;
DELETE FROM FACT_TRANSACTIONS;

INSERT INTO FACT_TRANSACTIONS (
    transaction_id, card_id, merchant_id, date_key, txn_date, txn_ts, txn_hour,
    amount, currency, channel, is_card_not_present, txn_city, txn_country,
    txn_lat, txn_lon, is_midnight_edge_window, was_midnight_24h_fixed,
    txn_count_10m, txn_count_1h, amt_sum_1h, dist_from_prev_km, mins_since_prev_txn,
    amount_zscore_card, amount_mod_zscore_mcc,
    rule_r1_amount_outlier, rule_r2_velocity_burst, rule_r3_geo_velocity,
    rule_r4_midnight_cnp, rule_r5_card_testing,
    rules_triggered_count, is_flagged_any_rule, is_flagged_multi_rule,
    fraud_risk_score, triggered_rules_label, is_fraud, fraud_scenario, flag_outcome
)
WITH normalized_stg AS (
    SELECT
        s.transaction_id,
        s.card_id,
        s.merchant_id,
        CASE
            WHEN SUBSTR(TRIM(s.txn_timestamp_raw), -8) = '24:00:00' THEN
                TO_TIMESTAMP(SUBSTR(TRIM(s.txn_timestamp_raw), 1, 10) || ' 00:00:00', 'YYYY-MM-DD HH24:MI:SS') + INTERVAL '1' DAY
            ELSE
                TO_TIMESTAMP(TRIM(s.txn_timestamp_raw), 'YYYY-MM-DD HH24:MI:SS')
        END AS txn_ts,
        CASE WHEN SUBSTR(TRIM(s.txn_timestamp_raw), -8) = '24:00:00' THEN 1 ELSE 0 END AS was_midnight_24h_fixed,
        s.amount,
        NVL(UPPER(TRIM(s.currency)), 'USD') AS currency,
        UPPER(TRIM(s.channel)) AS channel,
        s.is_card_not_present,
        s.txn_city,
        s.txn_country,
        s.txn_lat,
        s.txn_lon,
        s.is_fraud,
        s.fraud_scenario
    FROM STG_RAW_TRANSACTIONS s
    WHERE s.amount IS NOT NULL AND s.amount > 0
),
dedup_exact AS (
    SELECT
        n.*,
        ROW_NUMBER() OVER (PARTITION BY n.transaction_id ORDER BY n.txn_ts) AS rn_exact
    FROM normalized_stg n
),
dedup_near AS (
    SELECT
        d.*,
        LAG(d.txn_ts) OVER (
            PARTITION BY d.card_id, d.merchant_id, d.amount
            ORDER BY d.txn_ts, d.transaction_id
        ) AS prev_identical_ts
    FROM dedup_exact d
    WHERE d.rn_exact = 1
),
clean_txns AS (
    SELECT dn.*
    FROM dedup_near dn
    WHERE dn.prev_identical_ts IS NULL
       OR (
            EXTRACT(DAY    FROM (dn.txn_ts - dn.prev_identical_ts)) * 86400
          + EXTRACT(HOUR   FROM (dn.txn_ts - dn.prev_identical_ts)) * 3600
          + EXTRACT(MINUTE FROM (dn.txn_ts - dn.prev_identical_ts)) * 60
          + EXTRACT(SECOND FROM (dn.txn_ts - dn.prev_identical_ts))
       ) > 20
),
window_features AS (
    SELECT
        c.*,
        m.mcc_code,
        m.is_high_risk_mcc,
        -- Cross-midnight safe Oracle RANGE INTERVAL sliding windows
        COUNT(*) OVER (
            PARTITION BY c.card_id
            ORDER BY c.txn_ts
            RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW
        ) AS txn_count_10m,
        COUNT(*) OVER (
            PARTITION BY c.card_id
            ORDER BY c.txn_ts
            RANGE BETWEEN INTERVAL '1' HOUR PRECEDING AND CURRENT ROW
        ) AS txn_count_1h,
        SUM(c.amount) OVER (
            PARTITION BY c.card_id
            ORDER BY c.txn_ts
            RANGE BETWEEN INTERVAL '1' HOUR PRECEDING AND CURRENT ROW
        ) AS amt_sum_1h,
        -- LAG / LEAD per cardholder for geo-velocity and card-testing sequences
        LAG(c.txn_ts)  OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS prev_txn_ts,
        LAG(c.amount)  OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS prev_amount,
        LAG(c.txn_lat) OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS prev_lat,
        LAG(c.txn_lon) OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS prev_lon,
        LEAD(c.txn_ts) OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS next_txn_ts,
        LEAD(c.amount) OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS next_amount,
        LEAD(c.is_card_not_present) OVER (PARTITION BY c.card_id ORDER BY c.txn_ts, c.transaction_id) AS next_is_cnp,
        -- Cardholder spend baseline for statistical outlier Z-score
        AVG(c.amount)    OVER (PARTITION BY c.card_id) AS card_mean_amt,
        GREATEST(NVL(STDDEV(c.amount) OVER (PARTITION BY c.card_id), 25), 25) AS card_std_amt,
        COUNT(*)         OVER (PARTITION BY c.card_id) AS card_txn_count,
        MEDIAN(c.amount) OVER (PARTITION BY m.mcc_code) AS mcc_median_amt
    FROM clean_txns c
    JOIN DIM_MERCHANT m ON c.merchant_id = m.merchant_id
),
mad_enriched AS (
    SELECT
        w.*,
        GREATEST(
            NVL(MEDIAN(ABS(w.amount - w.mcc_median_amt)) OVER (PARTITION BY w.mcc_code), 15),
            15
        ) AS mcc_mad_amt,
        CASE
            WHEN w.prev_txn_ts IS NOT NULL THEN
                ROUND(
                    EXTRACT(DAY    FROM (w.txn_ts - w.prev_txn_ts)) * 1440
                  + EXTRACT(HOUR   FROM (w.txn_ts - w.prev_txn_ts)) * 60
                  + EXTRACT(MINUTE FROM (w.txn_ts - w.prev_txn_ts))
                  + EXTRACT(SECOND FROM (w.txn_ts - w.prev_txn_ts)) / 60,
                    2
                )
        END AS mins_since_prev_txn,
        CASE
            WHEN w.next_txn_ts IS NOT NULL THEN
                ROUND(
                    EXTRACT(DAY    FROM (w.next_txn_ts - w.txn_ts)) * 1440
                  + EXTRACT(HOUR   FROM (w.next_txn_ts - w.txn_ts)) * 60
                  + EXTRACT(MINUTE FROM (w.next_txn_ts - w.txn_ts))
                  + EXTRACT(SECOND FROM (w.next_txn_ts - w.txn_ts)) / 60,
                    2
                )
        END AS mins_to_next_txn,
        -- Great-circle Haversine distance in km (radians = deg * ACOS(-1) / 180)
        CASE
            WHEN w.prev_lat IS NOT NULL THEN
                ROUND(
                    6371 * 2 * ASIN(
                        LEAST(1, SQRT(
                            POWER(SIN(((w.txn_lat - w.prev_lat) * ACOS(-1) / 180) / 2), 2)
                            + COS(w.prev_lat * ACOS(-1) / 180)
                            * COS(w.txn_lat  * ACOS(-1) / 180)
                            * POWER(SIN(((w.txn_lon - w.prev_lon) * ACOS(-1) / 180) / 2), 2)
                        ))
                    ),
                    2
                )
            ELSE 0
        END AS dist_from_prev_km
    FROM window_features w
),
rules_scored AS (
    SELECT
        me.*,
        ROUND((me.amount - me.card_mean_amt) / me.card_std_amt, 3) AS amount_zscore_card,
        ROUND(0.6745 * (me.amount - me.mcc_median_amt) / me.mcc_mad_amt, 3) AS amount_mod_zscore_mcc,
        -- Midnight edge window (23:30 - 00:30)
        CASE
            WHEN (EXTRACT(HOUR FROM me.txn_ts) = 23 AND EXTRACT(MINUTE FROM me.txn_ts) >= 30)
              OR (EXTRACT(HOUR FROM me.txn_ts) = 0  AND EXTRACT(MINUTE FROM me.txn_ts) <= 30)
            THEN 1 ELSE 0
        END AS is_midnight_edge_window,
        -- Late-night risk window (23:30 - 04:30)
        CASE
            WHEN (EXTRACT(HOUR FROM me.txn_ts) = 23 AND EXTRACT(MINUTE FROM me.txn_ts) >= 30)
              OR (EXTRACT(HOUR FROM me.txn_ts) BETWEEN 0 AND 3)
              OR (EXTRACT(HOUR FROM me.txn_ts) = 4  AND EXTRACT(MINUTE FROM me.txn_ts) <= 30)
            THEN 1 ELSE 0
        END AS is_late_night_window
    FROM mad_enriched me
),
final_flags AS (
    SELECT
        rs.*,
        CASE
            WHEN (rs.card_txn_count >= 5 AND rs.amount_zscore_card >= 3.2 AND rs.amount >= 750)
              OR (rs.amount_mod_zscore_mcc >= 5.5 AND rs.amount >= 1100)
            THEN 1 ELSE 0
        END AS r1,
        CASE
            WHEN rs.txn_count_10m >= 3 OR rs.txn_count_1h >= 4
            THEN 1 ELSE 0
        END AS r2,
        CASE
            WHEN rs.mins_since_prev_txn IS NOT NULL AND rs.mins_since_prev_txn <= 60 AND rs.dist_from_prev_km > 500
            THEN 1 ELSE 0
        END AS r3,
        CASE
            WHEN rs.is_late_night_window = 1 AND rs.is_card_not_present = 1 AND rs.is_high_risk_mcc = 1 AND rs.amount >= 500
            THEN 1 ELSE 0
        END AS r4,
        CASE
            WHEN (rs.amount >= 300 AND rs.is_card_not_present = 1 AND rs.prev_amount <= 5 AND rs.mins_since_prev_txn <= 15)
              OR (rs.amount <= 5   AND rs.is_card_not_present = 1 AND rs.next_amount >= 300 AND rs.next_is_cnp = 1 AND rs.mins_to_next_txn <= 15)
            THEN 1 ELSE 0
        END AS r5
    FROM rules_scored rs
)
SELECT
    ff.transaction_id,
    ff.card_id,
    ff.merchant_id,
    TO_NUMBER(TO_CHAR(TRUNC(ff.txn_ts), 'YYYYMMDD')) AS date_key,
    TRUNC(ff.txn_ts) AS txn_date,
    ff.txn_ts,
    EXTRACT(HOUR FROM ff.txn_ts) AS txn_hour,
    ff.amount,
    ff.currency,
    ff.channel,
    ff.is_card_not_present,
    ff.txn_city,
    ff.txn_country,
    ff.txn_lat,
    ff.txn_lon,
    ff.is_midnight_edge_window,
    ff.was_midnight_24h_fixed,
    ff.txn_count_10m,
    ff.txn_count_1h,
    ff.amt_sum_1h,
    ff.dist_from_prev_km,
    ff.mins_since_prev_txn,
    ff.amount_zscore_card,
    ff.amount_mod_zscore_mcc,
    ff.r1, ff.r2, ff.r3, ff.r4, ff.r5,
    (ff.r1 + ff.r2 + ff.r3 + ff.r4 + ff.r5) AS rules_triggered_count,
    CASE WHEN (ff.r1 + ff.r2 + ff.r3 + ff.r4 + ff.r5) >= 1 THEN 1 ELSE 0 END AS is_flagged_any_rule,
    CASE WHEN (ff.r1 + ff.r2 + ff.r3 + ff.r4 + ff.r5) >= 2 THEN 1 ELSE 0 END AS is_flagged_multi_rule,
    LEAST(100, ff.r1 * 25 + ff.r2 * 40 + ff.r3 * 45 + ff.r4 * 35 + ff.r5 * 45) AS fraud_risk_score,
    NVL(
        RTRIM(
            CASE WHEN ff.r3 = 1 THEN 'R3_GEO_VELOCITY|' END ||
            CASE WHEN ff.r5 = 1 THEN 'R5_CARD_TESTING|' END ||
            CASE WHEN ff.r2 = 1 THEN 'R2_VELOCITY_BURST|' END ||
            CASE WHEN ff.r4 = 1 THEN 'R4_MIDNIGHT_CNP|' END ||
            CASE WHEN ff.r1 = 1 THEN 'R1_AMOUNT_OUTLIER|' END,
            '|'
        ),
        'NONE'
    ) AS triggered_rules_label,
    ff.is_fraud,
    ff.fraud_scenario,
    CASE
        WHEN (ff.r1 + ff.r2 + ff.r3 + ff.r4 + ff.r5) >= 1 AND ff.is_fraud = 1 THEN 'TP'
        WHEN (ff.r1 + ff.r2 + ff.r3 + ff.r4 + ff.r5) >= 1 AND ff.is_fraud = 0 THEN 'FP'
        WHEN (ff.r1 + ff.r2 + ff.r3 + ff.r4 + ff.r5) =  0 AND ff.is_fraud = 1 THEN 'FN'
        ELSE 'TN'
    END AS flag_outcome
FROM final_flags ff;

-- Step 4: Populate Bridge Table FACT_FRAUD_FLAGS
INSERT INTO FACT_FRAUD_FLAGS (flag_id, transaction_id, rule_id, date_key, fraud_risk_score, is_fraud)
SELECT
    ROW_NUMBER() OVER (ORDER BY date_key, transaction_id, rule_id) AS flag_id,
    transaction_id,
    rule_id,
    date_key,
    fraud_risk_score,
    is_fraud
FROM (
    SELECT transaction_id, 1 AS rule_id, date_key, fraud_risk_score, is_fraud FROM FACT_TRANSACTIONS WHERE rule_r1_amount_outlier = 1
    UNION ALL
    SELECT transaction_id, 2 AS rule_id, date_key, fraud_risk_score, is_fraud FROM FACT_TRANSACTIONS WHERE rule_r2_velocity_burst = 1
    UNION ALL
    SELECT transaction_id, 3 AS rule_id, date_key, fraud_risk_score, is_fraud FROM FACT_TRANSACTIONS WHERE rule_r3_geo_velocity = 1
    UNION ALL
    SELECT transaction_id, 4 AS rule_id, date_key, fraud_risk_score, is_fraud FROM FACT_TRANSACTIONS WHERE rule_r4_midnight_cnp = 1
    UNION ALL
    SELECT transaction_id, 5 AS rule_id, date_key, fraud_risk_score, is_fraud FROM FACT_TRANSACTIONS WHERE rule_r5_card_testing = 1
);

-- Step 5: Log clean warehouse counts
INSERT INTO DQ_AUDIT_LOG (metric_name, metric_value, notes)
SELECT 'CLEAN_FACT_ROW_COUNT', COUNT(*), 'Deduplicated valid transactions loaded into FACT_TRANSACTIONS'
FROM FACT_TRANSACTIONS;

INSERT INTO DQ_AUDIT_LOG (metric_name, metric_value, notes)
SELECT 'CLEAN_LABELLED_FRAUD_COUNT', SUM(is_fraud), 'Labelled fraud count after deduplication'
FROM FACT_TRANSACTIONS;

COMMIT;
