-- ============================================================================
-- 02_load_staging.ctl
-- Oracle SQL*Loader Control File for Raw Transactions Staging Ingestion
-- Usage:
--   sqlldr userid=fraud_user/password@ORCLPDB1 control=02_load_staging.ctl log=load_staging.log
-- ============================================================================

OPTIONS (SKIP=1, DIRECT=FALSE, ERRORS=500, ROWS=5000)
LOAD DATA
INFILE '../data/raw/transactions_raw.csv'
BADFILE 'transactions_raw.bad'
DISCARDFILE 'transactions_raw.dsc'
TRUNCATE
INTO TABLE STG_RAW_TRANSACTIONS
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    transaction_id       CHAR(30),
    card_id              CHAR(20),
    merchant_id          CHAR(20),
    txn_timestamp_raw    CHAR(30),
    amount               DECIMAL EXTERNAL NULLIF amount=BLANKS,
    currency             CHAR(10),
    channel              CHAR(30),
    is_card_not_present  INTEGER EXTERNAL,
    txn_city             CHAR(50),
    txn_country          CHAR(10),
    txn_lat              DECIMAL EXTERNAL,
    txn_lon              DECIMAL EXTERNAL,
    is_fraud             INTEGER EXTERNAL,
    fraud_scenario       CHAR(40),
    ingested_at          SYSDATE
)
