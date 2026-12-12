# Project Synopsis: Credit Card Transaction and Fraud Pattern Analysis

**Institution:** ABES Engineering College, Ghaziabad  
**Submitted By:** Shiv Goyal (`2500320101072`, B.Tech CSE, Section `CSE-32`)  
**Domain:** Banking and Finance Data Analytics  
**PDF Copy:** [reports/Project_Synopsis.pdf](../reports/Project_Synopsis.pdf)  
**GitHub Repository:** https://github.com/shivgoyal0307study-afk/credit-card-fraud-pattern-analysis/tree/main  
**Live Dashboard:** https://ccfrauddetector.netlify.app/

---

## 1. Introduction
Credit Card Transaction and Fraud Pattern Analysis is an end-to-end banking analytics solution built using **Python**, **Oracle SQL**, and **Power BI**. It cleans raw payment logs, resolves midnight timestamp edge cases and duplicate gateway retries, applies five rule-based and statistical outlier flags (`R1`–`R5`), evaluates flagged counts against labelled fraud using Precision and Recall, and surfaces interactive visuals with manual CSV upload and PDF/CSV export support.

## 2. Problem Statement
Raw credit card transaction feeds suffer from severe class imbalance (`>98%` legitimate), duplicate gateway retry records that distort velocity counters, and midnight edge cases (`24:00:00` strings and `23:55`–`00:05` bursts across calendar boundaries).

## 3. Objectives
- Clean raw logs in Python (channel standardization, `'24:00:00'` rollover fix, NULL/non-positive removal, exact and `<=20s` double-tap deduplication).
- Model a normalized Oracle SQL Star Schema (`FACT_TRANSACTIONS`, `FACT_FRAUD_FLAGS`, 4 dimensions) with continuous `TIMESTAMP` sliding-window (`RANGE BETWEEN INTERVAL`) and `LAG`/`LEAD` queries.
- Implement 5 fraud rules (`R1`–`R5`) plus `ANY_RULE` and `MULTI_RULE` policies, reporting Precision, Recall, F1, and Prevented Fraud ($).
- Provide a Power BI `.pbip`/TMDL semantic model and interactive Netlify-ready web dashboard with slicers, drill-down, manual CSV dataset upload, and PDF/CSV/JSON exports.

## 4. Key Results
- **Raw -> Clean**: `50,395` -> `50,038` clean transactions (`$14,660,645.68` spend; `800` labelled frauds / `1.60%` / `61.55:1` imbalance).
- **`ANY_RULE`**: `2,044` flagged vs `800` labelled (`96.63%` Recall, `37.82%` Precision, `$1,086,370.26` prevented loss).
- **`MULTI_RULE` (`>=2` rules)**: `392` flagged (`96.94%` Precision, only `12` false positives).
- **Midnight Edge (`23:30–00:30`)**: `847` transactions, `208` frauds (`24.56%` fraud rate), `89.42%` Recall, `84.55%` Precision.
