# Credit Card Transaction & Fraud Pattern Analysis

**Banking & Finance Analytics Project | Python + Oracle SQL + Power BI**

An end-to-end fraud pattern detection, data-quality remediation, and risk-monitoring solution built across **Python** (outlier & rule-based scoring), **Oracle SQL** (Star Schema DDL, SQL*Loader ETL, sliding-window velocity & `LAG`/`LEAD` checks, reporting views), and **Power BI** (`.pbip`/TMDL semantic model + DAX measures + interactive HTML preview dashboard).

---

## Key Highlights & Verified Metrics

| Metric | Value | Notes |
|---|---|---|
| **Raw Transactions Ingested** | `50,395` | Synthetic banking dataset (`seed=42`) with injected anomalies |
| **Data Quality Issues Remediated** | `357` rows dropped + `245` normalized | `179` exact duplicates, `118` near-duplicate double-taps (`<=20s`), `35` NULL amounts, `25` non-positive amounts, `45` invalid `'24:00:00'` midnight rollovers, `200` channel casing fixes |
| **Clean Fact Transactions** | `50,038` | Total spend volume: **`$14,660,645.68`** |
| **Labelled Fraud Cases** | `800` (`1.60%`) | **`61.55 : 1`** class imbalance (`$1,103,908.64` gross fraud exposure) |
| **Combined Rule Engine (`ANY_RULE`)** | **`2,044` flagged** vs `800` labelled | **Precision: `37.82%`** \| **Recall: `96.63%`** \| **F1: `0.544`** \| **Prevented Loss: `$1,086,370.26` (`98.41%` of fraud $)** |
| **High-Confidence Policy (`MULTI_RULE`)** | **`392` flagged** (`>=2` rules) | **Precision: `96.94%`** \| **Recall: `47.50%`** \| **F1: `0.638`** \| **Only `12` false positives (`0.024%` FPR)** |
| **Midnight Edge Risk (`23:30–00:30`)** | `208` frauds in `847` txns | **`24.56%`** fraud incidence (`89.42%` recall, `84.55%` precision) |

---

## Architecture & Star Schema

![Oracle SQL Star Schema](docs/images/star_schema_er.png)

### Fraud Pattern Visualizations

![Fraud Analysis Charts](docs/images/fraud_analysis_charts.png)

---

## Fraud Rules Implemented (`R1`–`R5`)

| Rule | Logic Summary | Flagged | TP | FP | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| **R1** | Cardholder Z-Score `>= 3.2` (or MCC MAD Z-Score `>= 5.5`) & high value | `867` | `333` | `534` | `38.41%` | `41.63%` | `0.400` |
| **R2** | Cross-midnight sliding velocity `>= 3` txns in 10 min (or `>= 4` in 1 hr) | `91` | `90` | `1` | `98.90%` | `11.25%` | `0.202` |
| **R3** | Impossible Geo-Velocity (`> 500 km` within `<= 60 min`) via `LAG` + Haversine | `970` | `310` | `660` | `31.96%` | `38.75%` | `0.350` |
| **R4** | Midnight/Late-Night (`23:30–04:30`) High-Value (`>=$500`) CNP at High-Risk MCC | `401` | `313` | `88` | `78.05%` | `39.12%` | `0.521` |
| **R5** | Card Testing (`<= $5` CNP micro-probe & `>= $300` CNP cashout within 15 min) | `210` | `210` | `0` | `100.00%` | `26.25%` | `0.416` |

---

## Repository Structure

```text
├── data/
│   ├── raw/                  # cardholders.csv, merchants.csv, transactions_raw.csv
│   ├── processed/            # transactions_clean.csv, fraud_rule_evaluation.csv, data_quality_metrics.json
│   └── warehouse/            # Star-schema CSVs (dim_*, fact_transactions.csv, fact_fraud_flags.csv)
├── python/
│   ├── generate_dataset.py             # Reproducible banking dataset generator (imbalance, dups, midnight cases)
│   ├── fraud_cleaning_and_rules.py     # Cleaning, deduplication, sliding velocity, outlier & 5-rule engine
│   ├── generate_charts_and_diagrams.py # Generates Star Schema ER diagram & 4-panel analytics figure
│   ├── build_html_dashboard.py         # Builds self-contained offline interactive HTML dashboard preview
│   ├── build_pdf_report.py             # Generates multi-page Executive PDF report (KPIs, charts, schema)
│   ├── build_synopsis_pdf.py           # Generates ABES-format academic Project Synopsis PDF
│   └── build_demo_video.py             # Captures live dashboard shots & builds narrated MP4 demo video
├── reports/
│   ├── Credit_Card_Fraud_Executive_Report.pdf # Multi-page PDF report with KPIs, graphs, ER & alerts
│   └── Project_Synopsis.pdf                   # 3-page academic Project Synopsis PDF
├── demo/
│   └── credit_card_fraud_demo.mp4      # Narrated 2m53s HD demo walkthrough (H.264 + AAC)
├── netlify.toml                        # Zero-build Netlify deployment config (serves dashboard at /)
├── notebooks/
│   └── credit_card_fraud_analysis.ipynb # Executed EDA, rule evaluation, and midnight edge-case notebook
├── sql/
│   ├── 01_ddl_star_schema.sql          # Oracle 19c+ DDL (staging, dimensions, fact, bridge, indexes)
│   ├── 02_load_*.ctl                   # Oracle SQL*Loader control files for raw CSVs
│   ├── 02_etl_load_warehouse.sql       # Oracle SQL ETL: 24:00:00 fix, dedup, window scoring, audit log
│   ├── 03_velocity_and_fraud_queries.sql # RANGE INTERVAL velocity, LAG/LEAD geo/testing, Precision/Recall SQL
│   └── 04_views_for_powerbi.sql        # Curated VW_PBI_* reporting views for Power BI
├── powerbi/
│   ├── CreditCardFraudAnalytics.pbip   # Power BI Project (PBIR Report + TMDL Semantic Model)
│   ├── CreditCardFraudAnalytics.SemanticModel/
│   ├── CreditCardFraudAnalytics.Report/
│   ├── DAX_Measures.dax                # Standalone DAX KPI, Precision, Recall & F1 measures
│   └── PowerBI_Build_Guide.md          # Instructions to open .pbip in Power BI Desktop & save as .pbix
├── dashboard_preview/
│   └── index.html                      # Interactive zero-dependency HTML dashboard (slicers + drill-down modal)
├── docs/
│   ├── 00_project_synopsis.md
│   ├── 01_problem_statement_and_kpis.md
│   ├── 02_star_schema_er_diagram.md
│   ├── 03_data_quality_report.md
│   ├── 04_insights_summary.md
│   └── 05_demo_video_script.md         # 3–4 minute demo walkthrough script & storyboard
├── tests/
│   └── test_fraud_pipeline.py          # Unit & integration tests (midnight parsing, dedup, all 5 rules)
└── README.md
```

---

## Quick Start

### 1. Run the Python Pipeline & Tests
```bash
python python/generate_dataset.py
python python/fraud_cleaning_and_rules.py
python python/generate_charts_and_diagrams.py
python python/build_html_dashboard.py
python python/build_pdf_report.py
python python/build_synopsis_pdf.py
python python/build_demo_video.py
python -m unittest discover -s tests -v
```

*(Optional CLI upload for your own CSV file: `python python/fraud_cleaning_and_rules.py --input path/to/your_transactions.csv --rebuild-dashboard`)*

### 2. Explore the Interactive Dashboard, Manual CSV Upload, PDF Exports & Demo Video
- **Project Synopsis**: Open [`reports/Project_Synopsis.pdf`](reports/Project_Synopsis.pdf) (or [`docs/00_project_synopsis.md`](docs/00_project_synopsis.md)).
- **Manual Dataset Upload**: In `dashboard_preview/index.html` (or on your Netlify site), click **Upload CSV Dataset** (or **Download CSV Template**) to clean, deduplicate, and score any custom transaction CSV directly in the browser and refresh all KPIs, charts, and exports.
- **Demo Video**: Watch [`demo/credit_card_fraud_demo.mp4`](demo/credit_card_fraud_demo.mp4) (`2m 53s` narrated walkthrough) alongside the storyboard in `docs/05_demo_video_script.md`.
- **Executive PDF Report**: Open [`reports/Credit_Card_Fraud_Executive_Report.pdf`](reports/Credit_Card_Fraud_Executive_Report.pdf) for a 5-page print-ready PDF containing KPIs, Rule Confusion Matrix, Data Quality Audit, Charts, Star Schema, and Flagged Transactions.
- **Instant Browser Preview & Live PDF/CSV Export**: Open `dashboard_preview/index.html` in any browser to slice by Channel, Card Tier, Merchant Category, Fraud Rule, Outcome (`TP`/`FP`/`FN`), and Midnight Edge Window, click any flagged row for full telemetry drill-down, or use the **Export** bar to save the **filtered dashboard & graphs as PDF**, **filtered transactions as CSV**, **rule matrix as CSV**, or **slice telemetry as JSON**.
- **Deploy on Netlify (Zero Build Step)**:
  1. Log in to [Netlify](https://app.netlify.com/) -> **Add new site -> Import an existing project -> GitHub** -> select `shivgoyal0307study-afk/credit-card-fraud-pattern-analysis`.
  2. Netlify automatically detects `netlify.toml` (`publish = "."`, empty build command) and serves `dashboard_preview/index.html` directly at your root URL (`/`), with `/reports/Credit_Card_Fraud_Executive_Report.pdf` and `/demo/credit_card_fraud_demo.mp4` live alongside it.
  3. Alternatively, run `npx netlify-cli deploy --prod --dir=.` from the repository root.
- **Power BI Desktop (`.pbip` -> `.pbix`)**: Follow `powerbi/PowerBI_Build_Guide.md` to open `powerbi/CreditCardFraudAnalytics.pbip` in Power BI Desktop and export a binary `.pbix` file. *(Note: Power BI Desktop is not pre-installed in this build environment, so the native `.pbip`/TMDL project and interactive HTML preview are provided in place of a compiled `.pbix` binary.)*

### 3. Deploy on Oracle Database
```bash
sqlplus fraud_user/password@ORCLPDB1 @sql/01_ddl_star_schema.sql
sqlldr userid=fraud_user/password@ORCLPDB1 control=sql/02_load_cardholders.ctl
sqlldr userid=fraud_user/password@ORCLPDB1 control=sql/02_load_merchants.ctl
sqlldr userid=fraud_user/password@ORCLPDB1 control=sql/02_load_staging.ctl
sqlplus fraud_user/password@ORCLPDB1 @sql/02_etl_load_warehouse.sql
sqlplus fraud_user/password@ORCLPDB1 @sql/04_views_for_powerbi.sql
```
*(Note: The Oracle SQL scripts were authored and statically reviewed against Oracle 19c+ syntax; no local Oracle Database instance was running in this environment to execute them live.)*
