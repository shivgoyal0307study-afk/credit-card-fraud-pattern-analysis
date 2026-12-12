-- ============================================================================
-- 02_load_merchants.ctl
-- Oracle SQL*Loader Control File for DIM_MERCHANT
-- ============================================================================
OPTIONS (SKIP=1, DIRECT=FALSE)
LOAD DATA
INFILE '../data/raw/merchants.csv'
TRUNCATE
INTO TABLE DIM_MERCHANT
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    merchant_id        CHAR(20),
    merchant_name      CHAR(80),
    mcc_code           CHAR(10),
    merchant_category  CHAR(60),
    merchant_city      CHAR(50),
    merchant_country   CHAR(10),
    merchant_lat       DECIMAL EXTERNAL,
    merchant_lon       DECIMAL EXTERNAL,
    is_high_risk_mcc   INTEGER EXTERNAL,
    cat_mean_amt       FILLER,
    cat_std_amt        FILLER
)
