-- ============================================================================
-- 01_ddl_star_schema.sql
-- Oracle Database Star Schema DDL for Credit Card Fraud & Velocity Analytics
-- Compatible with Oracle 19c / 21c / 23c
-- ============================================================================

-- Drop tables in dependency order (safe re-run)
BEGIN
    FOR t IN (
        SELECT table_name FROM user_tables
        WHERE table_name IN (
            'FACT_FRAUD_FLAGS',
            'FACT_TRANSACTIONS',
            'DIM_FRAUD_RULE',
            'DIM_MERCHANT',
            'DIM_CARDHOLDER',
            'DIM_DATE',
            'STG_RAW_TRANSACTIONS',
            'DQ_AUDIT_LOG'
        )
    ) LOOP
        EXECUTE IMMEDIATE 'DROP TABLE ' || t.table_name || ' CASCADE CONSTRAINTS';
    END LOOP;
END;
/

-- ============================================================================
-- 1. STAGING TABLE (Raw Ingestion Prior to Cleaning & Deduplication)
-- ============================================================================
CREATE TABLE STG_RAW_TRANSACTIONS (
    transaction_id       VARCHAR2(30),
    card_id              VARCHAR2(20),
    merchant_id          VARCHAR2(20),
    txn_timestamp_raw    VARCHAR2(30), -- Kept as VARCHAR2 to safely catch '24:00:00'
    amount               NUMBER(12, 2),
    currency             VARCHAR2(10),
    channel              VARCHAR2(30),
    is_card_not_present  NUMBER(1),
    txn_city             VARCHAR2(50),
    txn_country          VARCHAR2(10),
    txn_lat              NUMBER(9, 4),
    txn_lon              NUMBER(9, 4),
    is_fraud             NUMBER(1),
    fraud_scenario       VARCHAR2(40),
    ingested_at          TIMESTAMP DEFAULT SYSTIMESTAMP
);

-- ============================================================================
-- 2. DATA QUALITY AUDIT LOG
-- ============================================================================
CREATE TABLE DQ_AUDIT_LOG (
    audit_id             NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_timestamp        TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    metric_name          VARCHAR2(80) NOT NULL,
    metric_value         NUMBER(14, 4) NOT NULL,
    notes                VARCHAR2(250)
);

-- ============================================================================
-- 3. DIMENSION TABLES
-- ============================================================================
CREATE TABLE DIM_DATE (
    date_key             NUMBER(8)      NOT NULL,
    date_iso             DATE           NOT NULL,
    year_num             NUMBER(4)      NOT NULL,
    quarter_num          NUMBER(1)      NOT NULL,
    month_num            NUMBER(2)      NOT NULL,
    month_name           VARCHAR2(10)   NOT NULL,
    day_of_week          NUMBER(1)      NOT NULL,
    day_name             VARCHAR2(10)   NOT NULL,
    is_weekend           NUMBER(1)      NOT NULL CHECK (is_weekend IN (0, 1)),
    CONSTRAINT PK_DIM_DATE PRIMARY KEY (date_key),
    CONSTRAINT UQ_DIM_DATE_ISO UNIQUE (date_iso)
);

CREATE TABLE DIM_CARDHOLDER (
    card_id              VARCHAR2(20)   NOT NULL,
    customer_id          VARCHAR2(20)   NOT NULL,
    card_tier            VARCHAR2(15)   NOT NULL,
    credit_limit         NUMBER(12, 2)  NOT NULL,
    home_city            VARCHAR2(50)   NOT NULL,
    home_country         VARCHAR2(10)   NOT NULL,
    home_lat             NUMBER(9, 4),
    home_lon             NUMBER(9, 4),
    account_age_months   NUMBER(5)      NOT NULL,
    CONSTRAINT PK_DIM_CARDHOLDER PRIMARY KEY (card_id),
    CONSTRAINT CHK_CARD_LIMIT CHECK (credit_limit > 0)
);

CREATE TABLE DIM_MERCHANT (
    merchant_id          VARCHAR2(20)   NOT NULL,
    merchant_name        VARCHAR2(80)   NOT NULL,
    mcc_code             VARCHAR2(10)   NOT NULL,
    merchant_category    VARCHAR2(60)   NOT NULL,
    merchant_city        VARCHAR2(50)   NOT NULL,
    merchant_country     VARCHAR2(10)   NOT NULL,
    merchant_lat         NUMBER(9, 4),
    merchant_lon         NUMBER(9, 4),
    is_high_risk_mcc     NUMBER(1)      NOT NULL CHECK (is_high_risk_mcc IN (0, 1)),
    CONSTRAINT PK_DIM_MERCHANT PRIMARY KEY (merchant_id)
);

CREATE TABLE DIM_FRAUD_RULE (
    rule_id              NUMBER(3)      NOT NULL,
    rule_code            VARCHAR2(15)   NOT NULL,
    rule_name            VARCHAR2(100)  NOT NULL,
    severity             VARCHAR2(15)   NOT NULL,
    weight_score         NUMBER(3)      NOT NULL,
    CONSTRAINT PK_DIM_FRAUD_RULE PRIMARY KEY (rule_id),
    CONSTRAINT UQ_DIM_FRAUD_RULE_CODE UNIQUE (rule_code)
);

-- Seed 5 core fraud detection rules
INSERT INTO DIM_FRAUD_RULE (rule_id, rule_code, rule_name, severity, weight_score)
VALUES (1, 'R1', 'High-Amount Statistical Outlier (Z-Score/MAD)', 'MEDIUM', 25);
INSERT INTO DIM_FRAUD_RULE (rule_id, rule_code, rule_name, severity, weight_score)
VALUES (2, 'R2', 'Cross-Midnight Rapid Velocity Burst (10m/1h)', 'HIGH', 40);
INSERT INTO DIM_FRAUD_RULE (rule_id, rule_code, rule_name, severity, weight_score)
VALUES (3, 'R3', 'Impossible Geo-Velocity (>500 km in <=60m)', 'CRITICAL', 45);
INSERT INTO DIM_FRAUD_RULE (rule_id, rule_code, rule_name, severity, weight_score)
VALUES (4, 'R4', 'Midnight High-Value CNP at High-Risk MCC', 'HIGH', 35);
INSERT INTO DIM_FRAUD_RULE (rule_id, rule_code, rule_name, severity, weight_score)
VALUES (5, 'R5', 'Card Testing Micro-Probe & Cashout Pair', 'CRITICAL', 45);
COMMIT;

-- ============================================================================
-- 4. FACT TABLES
-- ============================================================================
CREATE TABLE FACT_TRANSACTIONS (
    transaction_id          VARCHAR2(30)   NOT NULL,
    card_id                 VARCHAR2(20)   NOT NULL,
    merchant_id             VARCHAR2(20)   NOT NULL,
    date_key                NUMBER(8)      NOT NULL,
    txn_date                DATE           NOT NULL,
    txn_ts                  TIMESTAMP      NOT NULL,
    txn_hour                NUMBER(2)      NOT NULL CHECK (txn_hour BETWEEN 0 AND 23),
    amount                  NUMBER(12, 2)  NOT NULL CHECK (amount > 0),
    currency                VARCHAR2(10)   DEFAULT 'USD' NOT NULL,
    channel                 VARCHAR2(25)   NOT NULL,
    is_card_not_present     NUMBER(1)      NOT NULL CHECK (is_card_not_present IN (0, 1)),
    txn_city                VARCHAR2(50),
    txn_country             VARCHAR2(10),
    txn_lat                 NUMBER(9, 4),
    txn_lon                 NUMBER(9, 4),
    is_midnight_edge_window NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_midnight_edge_window IN (0, 1)),
    was_midnight_24h_fixed  NUMBER(1)      DEFAULT 0 NOT NULL CHECK (was_midnight_24h_fixed IN (0, 1)),
    txn_count_10m           NUMBER(5)      DEFAULT 1 NOT NULL,
    txn_count_1h            NUMBER(5)      DEFAULT 1 NOT NULL,
    amt_sum_1h              NUMBER(14, 2)  DEFAULT 0 NOT NULL,
    dist_from_prev_km       NUMBER(10, 2)  DEFAULT 0,
    mins_since_prev_txn     NUMBER(12, 2),
    amount_zscore_card      NUMBER(8, 3),
    amount_mod_zscore_mcc   NUMBER(8, 3),
    rule_r1_amount_outlier  NUMBER(1)      DEFAULT 0 NOT NULL CHECK (rule_r1_amount_outlier IN (0, 1)),
    rule_r2_velocity_burst  NUMBER(1)      DEFAULT 0 NOT NULL CHECK (rule_r2_velocity_burst IN (0, 1)),
    rule_r3_geo_velocity    NUMBER(1)      DEFAULT 0 NOT NULL CHECK (rule_r3_geo_velocity IN (0, 1)),
    rule_r4_midnight_cnp    NUMBER(1)      DEFAULT 0 NOT NULL CHECK (rule_r4_midnight_cnp IN (0, 1)),
    rule_r5_card_testing    NUMBER(1)      DEFAULT 0 NOT NULL CHECK (rule_r5_card_testing IN (0, 1)),
    rules_triggered_count   NUMBER(2)      DEFAULT 0 NOT NULL,
    is_flagged_any_rule     NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_flagged_any_rule IN (0, 1)),
    is_flagged_multi_rule   NUMBER(1)      DEFAULT 0 NOT NULL CHECK (is_flagged_multi_rule IN (0, 1)),
    fraud_risk_score        NUMBER(3)      DEFAULT 0 NOT NULL CHECK (fraud_risk_score BETWEEN 0 AND 100),
    triggered_rules_label   VARCHAR2(150),
    is_fraud                NUMBER(1)      NOT NULL CHECK (is_fraud IN (0, 1)),
    fraud_scenario          VARCHAR2(40),
    flag_outcome            VARCHAR2(5)    CHECK (flag_outcome IN ('TP', 'FP', 'FN', 'TN')),
    CONSTRAINT PK_FACT_TRANSACTIONS PRIMARY KEY (transaction_id),
    CONSTRAINT FK_TXN_CARD     FOREIGN KEY (card_id)     REFERENCES DIM_CARDHOLDER (card_id),
    CONSTRAINT FK_TXN_MERCHANT FOREIGN KEY (merchant_id) REFERENCES DIM_MERCHANT (merchant_id),
    CONSTRAINT FK_TXN_DATE     FOREIGN KEY (date_key)    REFERENCES DIM_DATE (date_key)
);

CREATE TABLE FACT_FRAUD_FLAGS (
    flag_id                 NUMBER(12)     NOT NULL,
    transaction_id          VARCHAR2(30)   NOT NULL,
    rule_id                 NUMBER(3)      NOT NULL,
    date_key                NUMBER(8)      NOT NULL,
    fraud_risk_score        NUMBER(3)      NOT NULL,
    is_fraud                NUMBER(1)      NOT NULL CHECK (is_fraud IN (0, 1)),
    CONSTRAINT PK_FACT_FRAUD_FLAGS PRIMARY KEY (flag_id),
    CONSTRAINT FK_FLAG_TXN  FOREIGN KEY (transaction_id) REFERENCES FACT_TRANSACTIONS (transaction_id),
    CONSTRAINT FK_FLAG_RULE FOREIGN KEY (rule_id)        REFERENCES DIM_FRAUD_RULE (rule_id),
    CONSTRAINT FK_FLAG_DATE FOREIGN KEY (date_key)       REFERENCES DIM_DATE (date_key)
);

-- ============================================================================
-- 5. INDEXES FOR WINDOW FUNCTIONS & POWER BI SLICERS
-- ============================================================================
CREATE INDEX IDX_FACT_TXN_CARD_TS   ON FACT_TRANSACTIONS (card_id, txn_ts);
CREATE INDEX IDX_FACT_TXN_DATE_KEY  ON FACT_TRANSACTIONS (date_key);
CREATE INDEX IDX_FACT_TXN_MERCH     ON FACT_TRANSACTIONS (merchant_id);
CREATE INDEX IDX_FACT_TXN_FLAGS     ON FACT_TRANSACTIONS (is_flagged_any_rule, is_fraud, flag_outcome);
CREATE INDEX IDX_FACT_TXN_MIDNIGHT  ON FACT_TRANSACTIONS (is_midnight_edge_window, txn_hour);
CREATE INDEX IDX_FACT_FLAGS_RULE    ON FACT_FRAUD_FLAGS (rule_id, date_key);

COMMENT ON TABLE FACT_TRANSACTIONS IS 'Deduplicated, midnight-normalized credit card transaction fact table with velocity & fraud flags.';
COMMENT ON TABLE FACT_FRAUD_FLAGS  IS 'Bridge table mapping triggered fraud rules (R1-R5) to transactions for rule-level drill-down.';
