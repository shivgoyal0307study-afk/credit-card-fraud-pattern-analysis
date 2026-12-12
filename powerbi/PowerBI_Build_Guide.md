# Power BI Dashboard Build & `.pbix` Export Guide

> **Note on `.pbix` vs `.pbip`**: Because `.pbix` is a proprietary Microsoft binary archive (embedding an Analysis Services VertiPaq engine blob) and Power BI Desktop is not installed in the build environment, this repository provides the **native Power BI Project (`.pbip` + TMDL Semantic Model + PBIR Report)** in `powerbi/`, along with a self-contained **Interactive HTML Dashboard Preview** (`dashboard_preview/index.html`).

---

## Option A: Open the Pre-Built `.pbip` Project and Save as `.pbix` (Fastest)

1. Install **Power BI Desktop** (March 2024 or later) on Windows.
2. Enable **Power BI Project (.pbip)** and **TMDL format** under:
   `File -> Options and settings -> Options -> Preview features` (if running an older release; enabled by default in newer builds).
3. Double-click `powerbi/CreditCardFraudAnalytics.pbip`.
4. If your local repository lives at a path other than `C:\Users\Shiv\Desktop\HCL_PROJECT\data\warehouse`:
   - Click **Transform data -> Edit parameters**.
   - Update `DataFolderPath` to `<your-repo-path>\data\warehouse` and click **Apply changes**.
5. Verify the 3 report pages load:
   - **Page 1 — Executive Fraud Overview**: Date, Channel, Card Tier, and Midnight Edge Window slicers; 6 KPI cards (`Total Transactions`, `Flagged Transactions`, `Labelled Fraud Count`, `Precision`, `Recall`, `Prevented Fraud Loss ($)`); Daily Trend line chart & Hourly Fraud Rate column chart.
   - **Page 2 — Flagged Transactions & Rules**: Rule Code (`R1`–`R5`) and Flag Outcome (`TP`, `FP`, `FN`) slicers; Rule Precision vs. Recall bar chart; Flagged Transaction Drill-Down table.
   - **Page 3 — Merchant & Cardholder Drill-Down**: Hierarchical drill-down (`Country -> Category -> Merchant` and `Country -> City -> Tier -> Card`).
6. Click **File -> Save as** and select **Power BI report files (`*.pbix`)** to save `powerbi/CreditCardFraudAnalytics.pbix`.

---

## Option B: Connect Directly to Oracle Database Views (Production Mode)

1. Run `sql/01_ddl_star_schema.sql`, load CSVs using SQL*Loader (`sql/02_load_*.ctl`), execute `sql/02_etl_load_warehouse.sql`, and create views via `sql/04_views_for_powerbi.sql`.
2. In Power BI Desktop, choose **Get Data -> Oracle database**, enter your TNS service name (`ORCLPDB1`), and import:
   - `VW_PBI_TRANSACTION_FACT`
   - `VW_PBI_FLAGGED_TRANSACTIONS`
   - `VW_PBI_RULE_PERFORMANCE`
   - `VW_PBI_DAILY_KPI_TREND`
   - `VW_PBI_HOURLY_MIDNIGHT_PROFILE`
3. Paste the measures from `powerbi/DAX_Measures.dax`.

---

## Option C: Instant Browser Preview (No Power BI Desktop Required)

Open `dashboard_preview/index.html` directly in Chrome, Edge, or Firefox to interact with live slicers, rule precision/recall comparisons, hourly midnight heat-profiles, and the filterable flagged-transaction investigation grid.
