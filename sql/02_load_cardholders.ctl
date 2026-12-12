-- ============================================================================
-- 02_load_cardholders.ctl
-- Oracle SQL*Loader Control File for DIM_CARDHOLDER
-- ============================================================================
OPTIONS (SKIP=1, DIRECT=FALSE)
LOAD DATA
INFILE '../data/raw/cardholders.csv'
TRUNCATE
INTO TABLE DIM_CARDHOLDER
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
(
    card_id            CHAR(20),
    customer_id        CHAR(20),
    card_tier          CHAR(15),
    credit_limit       DECIMAL EXTERNAL,
    home_city          CHAR(50),
    home_country       CHAR(10),
    home_lat           DECIMAL EXTERNAL,
    home_lon           DECIMAL EXTERNAL,
    account_age_months INTEGER EXTERNAL
)
