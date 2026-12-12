# Star Schema & Entity-Relationship Architecture

## Visual Star Schema Diagram

![Oracle SQL Star Schema Diagram](images/star_schema_er.png)

## Mermaid ER Diagram

```mermaid
erDiagram
    DIM_CARDHOLDER ||--o{ FACT_TRANSACTIONS : "1:N (card_id)"
    DIM_MERCHANT ||--o{ FACT_TRANSACTIONS : "1:N (merchant_id)"
    DIM_DATE ||--o{ FACT_TRANSACTIONS : "1:N (date_key)"
    FACT_TRANSACTIONS ||--o{ FACT_FRAUD_FLAGS : "1:N (transaction_id)"
    DIM_FRAUD_RULE ||--o{ FACT_FRAUD_FLAGS : "1:N (rule_id)"

    FACT_TRANSACTIONS {
        varchar2 transaction_id PK
        varchar2 card_id FK
        varchar2 merchant_id FK
        number date_key FK
        timestamp txn_ts
        number amount
        varchar2 channel
        number is_card_not_present
        number is_midnight_edge_window
        number txn_count_10m
        number txn_count_1h
        number dist_from_prev_km
        number amount_zscore_card
        number rules_triggered_count
        number is_flagged_any_rule
        number fraud_risk_score
        number is_fraud
        varchar2 flag_outcome
    }

    DIM_CARDHOLDER {
        varchar2 card_id PK
        varchar2 customer_id
        varchar2 card_tier
        number credit_limit
        varchar2 home_city
        varchar2 home_country
        number account_age_months
    }

    DIM_MERCHANT {
        varchar2 merchant_id PK
        varchar2 merchant_name
        varchar2 mcc_code
        varchar2 merchant_category
        varchar2 merchant_city
        varchar2 merchant_country
        number is_high_risk_mcc
    }

    DIM_DATE {
        number date_key PK
        date date_iso
        number year_num
        number quarter_num
        varchar2 month_name
        varchar2 day_name
        number is_weekend
    }

    DIM_FRAUD_RULE {
        number rule_id PK
        varchar2 rule_code
        varchar2 rule_name
        varchar2 severity
        number weight_score
    }

    FACT_FRAUD_FLAGS {
        number flag_id PK
        varchar2 transaction_id FK
        number rule_id FK
        number date_key FK
        number fraud_risk_score
        number is_fraud
    }
```

## End-to-End Pipeline Architecture

```mermaid
flowchart LR
    A["Raw CSV Logs (transactions_raw.csv, 50,395 rows)"] --> B["Python Cleaning & Rule Engine (fraud_cleaning_and_rules.py)"]
    A --> C["Oracle SQL*Loader Staging (STG_RAW_TRANSACTIONS)"]
    C --> D["Oracle ETL & Window Functions (02_etl_load_warehouse.sql)"]
    B --> E["Warehouse Star Schema CSVs (data/warehouse/)"]
    D --> F["Oracle Reporting Views (VW_PBI_*)"]
    E --> G["Power BI Project (.pbip / TMDL) & Interactive HTML Preview"]
    F --> G
```

## Schema Design Decisions
1. **Fact Grain**: `FACT_TRANSACTIONS` stores exactly **one row per deduplicated, valid transaction** (`50,038` clean rows).
2. **Bridge Table (`FACT_FRAUD_FLAGS`)**: Because a single transaction can trigger multiple rules (e.g., both `R3` geo-velocity and `R4` midnight CNP), `FACT_FRAUD_FLAGS` resolves the many-to-many relationship between `FACT_TRANSACTIONS` and `DIM_FRAUD_RULE`, enabling clean Power BI rule-slicer filtering without duplicating transaction amounts.
3. **Midnight-Safe Temporal Keys**: `txn_ts` (`TIMESTAMP`) retains exact second precision for `RANGE BETWEEN INTERVAL` window functions across calendar boundaries, while `date_key` (`YYYYMMDD`) links to `DIM_DATE` for fast Power BI calendar drill-down.
