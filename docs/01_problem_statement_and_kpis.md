# Problem Statement & KPI Definitions

## 1. Business Problem Statement
Retail card issuers face substantial financial and reputational exposure from unauthorized card-not-present (CNP) purchases, compromised-card velocity bursts, and cross-border counterfeit skimming. However, fraud detection operates in a **severely imbalanced environment** (`~1.6%` fraud incidence, or `61.55` legitimate transactions for every `1` fraudulent transaction). Overly aggressive rules create false positives that block genuine cardholders ("false declines") and overwhelm fraud operations teams, whereas naive rules miss subtle attack vectors—especially **duplicate retry noise** and **cross-midnight velocity bursts** (`23:55` to `00:05`) that break date-partitioned SQL aggregations.

This project builds an end-to-end **Python + Oracle SQL + Power BI** fraud analytics pipeline that:
1. Cleans raw transaction logs (resolving `'24:00:00'` midnight rollover timestamps, dropping corrupt amounts, and deduplicating exact + near-duplicate double-taps).
2. Engineers statistical outlier features (cardholder Z-Score and category Modified Z-Score/MAD) alongside Oracle SQL `RANGE BETWEEN INTERVAL` sliding-window velocity and `LAG`/`LEAD` geo-travel checks.
3. Evaluates **5 interpretable fraud rules (`R1`–`R5`)** plus composite alert policies against ground-truth `is_fraud` labels using **Precision, Recall, F1-Score, False Positive Rate, and Prevented Fraud Dollars**.
4. Surfaces flagged transactions, rule tradeoffs, and cardholder/merchant drill-downs inside an interactive Star Schema semantic model and Power BI view.

---

## 2. Fraud Rule Specifications

| Rule Code | Rule Name | Detection Logic | Severity | Risk Weight |
|---|---|---|---|---|
| **R1** | High-Amount Statistical Outlier | `(card_txn_count >= 5 AND z_score >= 3.2 AND amount >= $750)` OR `(category_MAD_z >= 5.5 AND amount >= $1,100)` | MEDIUM | 25 |
| **R2** | Cross-Midnight Rapid Velocity Burst | `txn_count_10m >= 3` OR `txn_count_1h >= 4` using continuous timestamp sliding window (`RANGE BETWEEN INTERVAL`) | HIGH | 40 |
| **R3** | Impossible Geo-Velocity | Haversine distance from prior transaction `> 500 km` within `<= 60 minutes` (`> 500 km/h` implied speed) | CRITICAL | 45 |
| **R4** | Midnight High-Value CNP | Late-night window (`23:30–04:30`) AND `is_card_not_present = 1` AND `is_high_risk_mcc = 1` AND `amount >= $500` | HIGH | 35 |
| **R5** | Card Testing Sequence | Micro-probe (`<= $5`, CNP) paired within `<= 15 minutes` with cashout (`>= $300`, CNP) via `LAG`/`LEAD` | CRITICAL | 45 |

---

## 3. KPI & Evaluation Metric Definitions

| KPI | Mathematical Definition | Operational Purpose |
|---|---|---|
| **Labelled Fraud Rate (%)** | $\frac{\text{Labelled Fraud Count}}{\text{Total Clean Transactions}} \times 100$ | Tracks baseline fraud prevalence across channels, MCCs, and hours |
| **Flagged Count** | $\text{TP} + \text{FP}$ | Measures alert volume routed to automated block or analyst review |
| **Precision** | $\frac{\text{TP}}{\text{TP} + \text{FP}}$ | Fraction of flagged alerts that are true fraud (measures false-decline friction) |
| **Recall (Detection Rate)** | $\frac{\text{TP}}{\text{TP} + \text{FN}}$ | Fraction of actual labelled fraud successfully caught |
| **F1-Score** | $\frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}}$ | Harmonic balance between alert accuracy and fraud capture |
| **False Positive Rate (FPR)** | $\frac{\text{FP}}{\text{FP} + \text{TN}}$ | Proportion of legitimate transactions falsely flagged |
| **Prevented Fraud Loss ($)** | $\sum \text{Amount}_{\text{TP}}$ | Gross dollar volume of true fraud intercepted by rules |
| **Missed Fraud Loss ($)** | $\sum \text{Amount}_{\text{FN}}$ | Residual dollar exposure from unflagged fraudulent transactions |
