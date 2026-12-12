# Demo Video Storyboard & Narration Script (3–4 Minutes)

**Title**: Credit Card Transaction & Fraud Pattern Analysis (Python + Oracle SQL + Power BI)

---

## Scene 1: Problem & Business Context (0:00 – 0:40)
- **Visual**: Show `docs/01_problem_statement_and_kpis.md` and `docs/images/star_schema_er.png`.
- **Narration**:
  > "Card fraud detection operates under a sharp `61.5 : 1` class imbalance—only `1.60%` of transactions are fraudulent, yet they represent over `$1.10M` in exposure across 90 days. In this project, we built an end-to-end banking fraud analytics pipeline using Python, Oracle SQL, and Power BI that handles severe imbalance, payment-retry duplicates, and midnight timestamp edge cases."

## Scene 2: Python Cleaning, Midnight Edge Cases & 5 Fraud Rules (0:40 – 1:35)
- **Visual**: Walk through `python/fraud_cleaning_and_rules.py` and executed `notebooks/credit_card_fraud_analysis.ipynb`.
- **Narration**:
  > "First, our Python pipeline remediates raw transaction logs: normalizing `45` invalid `24:00:00` midnight rollover strings to the next day `00:00:00`, dropping `60` missing or negative amount records, and deduplicating `179` exact duplicates plus `118` double-tap retries within 20 seconds—leaving `50,038` clean transactions. We then engineer sliding 10-minute velocity counts, Haversine travel distances, and cardholder spend Z-scores across five complementary fraud rules (`R1`–`R5`)."

## Scene 3: Oracle SQL Star Schema & Window Functions (1:35 – 2:30)
- **Visual**: Open `sql/01_ddl_star_schema.sql`, `sql/03_velocity_and_fraud_queries.sql`, and `sql/04_views_for_powerbi.sql`.
- **Narration**:
  > "On the database layer, we model a normalized Oracle Star Schema (`FACT_TRANSACTIONS`, `DIM_CARDHOLDER`, `DIM_MERCHANT`, `DIM_DATE`, `DIM_FRAUD_RULE`, and bridge table `FACT_FRAUD_FLAGS`). Rather than grouping by calendar date—which breaks bursts crossing midnight—our Oracle queries use `RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING` on `TIMESTAMP`, `LAG`/`LEAD` for card-testing and geo-velocity jumps, and `SQL` confusion matrices reporting Precision and Recall directly in `VW_PBI_RULE_PERFORMANCE`."

## Scene 4: Interactive Dashboard & Flagged-Transaction Drill-Down (2:30 – 3:30)
- **Visual**: Open `dashboard_preview/index.html` (and show `powerbi/CreditCardFraudAnalytics.pbip` project files).
  1. Toggle **Time Window -> Midnight Edge (23:30–00:30)** to show fraud rate jumping to `24.56%`.
  2. Filter **Rule -> R5 (Card Testing)** (`100%` precision) vs **ANY_RULE** (`96.63%` recall, `$1.09M` prevented loss).
  3. Switch to **2. Flagged Transaction View**, search for a flagged record, and click a row to open the **Drill-Down Modal** showing 10-minute velocity, Haversine distance, Z-score, and ground-truth comparison.
- **Narration**:
  > "In our Power BI semantic model and interactive preview dashboard, analysts slice by channel, card tier, merchant category, and midnight window. By tiering `MULTI_RULE` alerts (`96.94%` precision, only 12 false positives) to auto-block and single-rule alerts to 2FA step-up, banks stop `98.4%` of fraud dollars with minimal customer friction."
