# Data Quality & Remediation Report

**Source Dataset**: `data/raw/transactions_raw.csv`  
**Clean Warehouse Output**: `data/processed/transactions_clean.csv` & `data/warehouse/fact_transactions.csv`  
**Audit Telemetry Source**: `data/processed/data_quality_metrics.json`

---

## 1. Executive Audit Summary

| Stage / Data Quality Check | Row / Issue Count | Disposition & Remediation |
|---|---|---|
| **Raw Transactions Ingested** | **50,395** | Loaded into staging (`806` raw labelled fraud records) |
| Channel Casing / Whitespace Issues | `200` | Normalized via `STR.STRIP().UPPER()` (`UPPER(TRIM(channel))` in Oracle) |
| Invalid `'24:00:00'` Midnight Timestamps | `45` | Rolled forward safely to next calendar day `00:00:00` (`was_midnight_24h_fixed = 1`) |
| Missing `amount` (`NULL` / `NaN`) | `35` | Dropped from analytical fact table (`0` fraud rows impacted) |
| Non-Positive `amount` (`<= 0`) | `25` | Dropped from analytical fact table (`0` fraud rows impacted) |
| Exact Duplicate `transaction_id` | `179` | Deduplicated via chronological `ROW_NUMBER()` keeping first occurrence (`6` duplicate fraud records removed) |
| Near-Duplicate Double-Taps (`<= 20 sec`) | `118` | Deduplicated by `(card_id, merchant_id, amount)` within `<= 20s` via `LAG(txn_ts)` |
| **Clean Deduplicated Fact Rows** | **50,038** | Loaded into `FACT_TRANSACTIONS` (`49,238` legitimate, `800` labelled fraud) |

**Reconciliation Check**: `50,395 - 35 - 25 - 179 - 118 = 50,038` clean rows (`100%` accounted for).

---

## 2. Key Data Engineering Challenges Addressed

### A. Severe Class Imbalance (`61.55 : 1`)
- Clean legitimate transactions: **`49,238`** (`98.4012%`)
- Clean labelled fraud transactions: **`800`** (`1.5988%`)
- **Impact**: Overall accuracy is misleading (a naive all-zero classifier scores `98.40%` accuracy while missing 100% of fraud). Accordingly, all rule evaluations track **Precision, Recall, F1-Score, False Positive Rate, and Prevented Fraud Dollars ($)** rather than accuracy.

### B. Exact vs. Near-Duplicate Transactions
- Payment gateway retries create **exact duplicates** (identical `transaction_id`) as well as **near-duplicate double-taps** (new `transaction_id`, identical `card_id + merchant_id + amount` within 3–18 seconds).
- **Risk if uncleaned**: Near-duplicate double-taps inflate `txn_count_10m` velocity checks, causing false positives on legitimate shoppers!
- **Solution**: Deduplicate `(card_id, merchant_id, amount)` within `<= 20 seconds` *before* running velocity windows, while preserving rapid **cross-merchant** velocity bursts (`R2`).

### C. Midnight Time Edge Cases
1. **Malformed `'24:00:00'` Strings (`45` rows)**: Standard `TO_TIMESTAMP(..., 'YYYY-MM-DD HH24:MI:SS')` in Oracle and `pd.to_datetime` in Python fail on hour `24`. Both `fraud_cleaning_and_rules.py` and `02_etl_load_warehouse.sql` explicitly roll `YYYY-MM-DD 24:00:00` to `(YYYY-MM-DD + 1 day) 00:00:00`.
2. **Cross-Midnight Velocity Continuity**: Grouping transactions by `DATE(txn_ts)` splits `23:57` and `00:02` bursts across separate calendar partitions! Using continuous `TIMESTAMP` epochs in Python and Oracle's `RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING AND CURRENT ROW` captures cross-midnight fraud bursts seamlessly.
3. **Midnight Edge Exposure (`23:30–00:30`)**: Contains **`847`** transactions, of which **`208`** are fraudulent (**`24.56%`** fraud incidence vs. `1.20%` outside the midnight edge window).
