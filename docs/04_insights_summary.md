# Fraud Pattern Analysis — Insights Summary

![Fraud Analytics Summary Charts](images/fraud_analysis_charts.png)

---

## 1. Rule Performance & Flagged vs. Labelled Fraud Comparison
Across **`50,038`** cleaned transactions (**`$14,660,645.68`** total spend), there are **`800`** labelled fraud transactions (**`$1,103,908.64`** gross fraud exposure; **`1.60%`** incidence).

| Rule / Policy | Flagged Count | Labelled Fraud | True Positives (TP) | False Positives (FP) | False Negatives (FN) | Precision | Recall | F1-Score | Prevented Loss ($) |
|---|---|---|---|---|---|---|---|---|---|
| **R1** (High-Amount Outlier) | `867` | `800` | `333` | `534` | `467` | `38.41%` | `41.63%` | `0.400` | `$806,637.79` |
| **R2** (Cross-Midnight Velocity) | `91` | `800` | `90` | `1` | `710` | `98.90%` | `11.25%` | `0.202` | `$52,914.54` |
| **R3** (Impossible Geo-Velocity) | `970` | `800` | `310` | `660` | `490` | `31.96%` | `38.75%` | `0.350` | `$315,860.42` |
| **R4** (Midnight High-Value CNP) | `401` | `800` | `313` | `88` | `487` | `78.05%` | `39.12%` | `0.521` | `$451,493.36` |
| **R5** (Card Testing Sequence) | `210` | `800` | `210` | `0` | `590` | `100.00%` | `26.25%` | `0.416` | `$120,811.91` |
| **ANY_RULE (`>= 1` Rule)** | **`2,044`** | **`800`** | **`773`** | **`1,271`** | **`27`** | **`37.82%`** | **`96.63%`** | **`0.544`** | **`$1,086,370.26`** |
| **MULTI_RULE (`>= 2` Rules)** | **`392`** | **`800`** | **`380`** | **`12`** | **`420`** | **`96.94%`** | **`47.50%`** | **`0.638`** | **`$551,361.28`** |

---

## 2. Key Analytical Insights

1. **Complementary Rules Capture 96.63% of Fraud Cases and 98.41% of Fraud Dollars**:
   - Individual rules target distinct attack vectors (`R2` velocity precision = `98.90%`; `R5` card testing precision = `100.00%`; `R4` midnight CNP precision = `78.05%`), so no single rule alone achieves high recall (`11.25%`–`41.63%`).
   - Combining all 5 rules (`ANY_RULE`) elevates recall to **`96.63%`** (`773 / 800`), preventing **`$1,086,370.26`** in fraud loss while leaving only `27` early-burst transactions (`$17,538.38`) unflagged.

2. **Two-Tier Triage Balances Customer Friction vs. Loss Prevention**:
   - Triggering a hard card block on `ANY_RULE` would generate `1,271` false declines (`2.58%` FPR).
   - Routing **`MULTI_RULE` (`>= 2` rules, `96.94%` precision, only `12` false positives / `0.024%` FPR)** to **automated card block**, while routing single-rule triggers (`1,652` alerts) to **low-friction 3DS/SMS step-up authentication**, captures high-confidence attacks without alienating legitimate cardholders.

3. **Extreme Late-Night & Midnight Risk Concentration**:
   - Transactions during the late-night window (`23:30–04:30`) represent only `4.36%` of total volume (`2,183 / 50,038`) yet account for **`50.38%` (`403 / 800`) of all fraud**—an **`18.46%` fraud rate** (over **22× higher** than the `0.83%` daytime fraud rate).
   - Inside the immediate midnight edge window (`23:30–00:30`), fraud incidence surges to **`24.56%`** (`208 / 847`), where the rule engine achieves **`89.42%` recall** and **`84.55%` precision**.

4. **Channel & MCC Concentration**:
   - **`ONLINE` (CNP)** accounts for **`82.00%` (`656 / 800`)** of all fraud (`4.56%` channel fraud rate), followed by `POS_CHIP` (`144` frauds, `0.69%`, primarily driven by cross-border impossible-travel skimming). `CONTACTLESS` and `MOBILE_WALLET` recorded `0` fraud events.
   - Top-5 high-risk merchant categories (`Online Gaming & Betting` `3.23%`, `Jewelry & Luxury Goods` `3.11%`, `Electronics & Appliances` `2.92%`, `Crypto & Wire Transfers` `2.80%`, `Airlines & Travel` `2.77%`) account for **`94.63%` (`757 / 800`)** of all labelled fraud.

5. **False-Positive Diagnosis & Next-Step Tuning**:
   - `R3` (`660` FP) and `R1` (`534` FP) drive `94%` of false alarms because ~4% of legitimate shoppers occasionally make legitimate foreign or large luxury purchases. Enriching `R3` with a **trusted travel itinerary / mobile device IP match** and exempting recurring verified merchants from `R1` would sharply lift `ANY_RULE` precision above `65%` without sacrificing recall.
