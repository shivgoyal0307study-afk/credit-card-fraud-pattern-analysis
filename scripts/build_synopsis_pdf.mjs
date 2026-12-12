import fs from "fs";
import path from "path";
import PDFDocument from "pdfkit";
import { fileURLToPath } from "url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const root = path.resolve(__dirname, "..");
const outPath = path.join(root, "reports", "Project_Synopsis.pdf");

const DARK_NAVY = "#1E3A5F";
const ROYAL_BLUE = "#1D64D8";
const BODY_INK = "#1F2937";
const MUTED = "#6B7280";
const BORDER = "#D1D5DB";

const PAGE_W = 595.32;
const PAGE_H = 841.92;
const MARGIN_X = 56;
const MARGIN_TOP = 46;
const MARGIN_BOTTOM = 54;
const CONTENT_W = PAGE_W - MARGIN_X * 2;

const doc = new PDFDocument({
  size: [PAGE_W, PAGE_H],
  margins: {
    top: MARGIN_TOP,
    bottom: MARGIN_BOTTOM,
    left: MARGIN_X,
    right: MARGIN_X,
  },
  bufferPages: true,
  info: {
    Title: "Project Synopsis - Credit Card Transaction and Fraud Pattern Analysis",
    Author: "Shiv Goyal",
  },
});

const stream = fs.createWriteStream(outPath);
doc.pipe(stream);

function ensureSpace(neededHeight) {
  if (doc.y + neededHeight > PAGE_H - MARGIN_BOTTOM) {
    doc.addPage();
  }
}

function addSectionHeading(text) {
  ensureSpace(34);
  doc.moveDown(0.42);
  doc
    .font("Helvetica-Bold")
    .fontSize(11)
    .fillColor(ROYAL_BLUE)
    .text(text, MARGIN_X, doc.y, { width: CONTENT_W, align: "left" });
  doc.moveDown(0.24);
}

function addParagraph(text) {
  doc.font("Helvetica").fontSize(9.5);
  const h = doc.heightOfString(text, {
    width: CONTENT_W,
    align: "left",
    lineGap: 2.4,
  });
  ensureSpace(h + 5);
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(text, MARGIN_X, doc.y, {
      width: CONTENT_W,
      align: "left",
      lineGap: 2.4,
    });
  doc.moveDown(0.35);
}

function addBullet(text, indent = 14) {
  const full = `\u2022  ${text}`;
  doc.font("Helvetica").fontSize(9.5);
  const h = doc.heightOfString(full, {
    width: CONTENT_W - indent,
    align: "left",
    lineGap: 2.6,
  });
  ensureSpace(h + 4);
  const y = doc.y;
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text("\u2022", MARGIN_X + 2, y, { width: 10, align: "left" });
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(text, MARGIN_X + indent, y, {
      width: CONTENT_W - indent,
      align: "left",
      lineGap: 2.6,
    });
  doc.moveDown(0.32);
}

function addNumberedOrLettered(prefix, text, indent = 16) {
  doc.font("Helvetica").fontSize(9.5);
  const h = doc.heightOfString(text, {
    width: CONTENT_W - indent,
    align: "left",
    lineGap: 2.6,
  });
  ensureSpace(h + 4);
  const y = doc.y;
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(prefix, MARGIN_X + 2, y, { width: indent, align: "left" });
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(text, MARGIN_X + indent, y, {
      width: CONTENT_W - indent,
      align: "left",
      lineGap: 2.6,
    });
  doc.moveDown(0.32);
}

function addModuleItem(text) {
  doc.font("Helvetica").fontSize(9.5);
  const h = doc.heightOfString(text, {
    width: CONTENT_W,
    align: "left",
    lineGap: 2.3,
  });
  ensureSpace(h + 4);
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(text, MARGIN_X, doc.y, {
      width: CONTENT_W,
      align: "left",
      lineGap: 2.3,
    });
  doc.moveDown(0.3);
}

// --- COVER HEADER (Matching reference layout exactly) ---
doc
  .font("Helvetica-Bold")
  .fontSize(14.5)
  .fillColor(DARK_NAVY)
  .text("ABES ENGINEERING COLLEGE, GHAZIABAD", MARGIN_X, MARGIN_TOP, {
    width: CONTENT_W,
    align: "center",
  });

doc.moveDown(1.0);
doc
  .font("Helvetica-Bold")
  .fontSize(11.5)
  .fillColor(ROYAL_BLUE)
  .text("PROJECT SYNOPSIS", MARGIN_X, doc.y, {
    width: CONTENT_W,
    align: "center",
  });

doc.moveDown(0.85);
doc
  .font("Helvetica-Bold")
  .fontSize(18.5)
  .fillColor(DARK_NAVY)
  .text("CREDIT CARD TRANSACTION AND FRAUD\nPATTERN ANALYSIS", MARGIN_X, doc.y, {
    width: CONTENT_W,
    align: "center",
    lineGap: 3,
  });

doc.moveDown(0.7);
doc
  .font("Helvetica")
  .fontSize(9.8)
  .fillColor(BODY_INK)
  .text("Banking & Finance Data Analytics", MARGIN_X, doc.y, {
    width: CONTENT_W,
    align: "left",
  });

doc.moveDown(1.5);

// --- STUDENT INFO TABLE (Pure white background, thin light gray border) ---
const studentRows = [
  ["Submitted By", "Shiv Goyal"],
  ["Course", "B.Tech \u2013 Computer Science and Engineering"],
  ["College", "ABES Engineering College, Ghaziabad"],
  ["Roll Number", "2500320101072"],
  ["Section", "CSE-32"],
];

const col1W = 122;
const col2W = CONTENT_W - col1W;
const rowH = 26;
let tableY = doc.y;

doc.lineWidth(0.6).strokeColor(BORDER);
studentRows.forEach(([label, val], idx) => {
  const y = tableY + idx * rowH;
  doc.rect(MARGIN_X, y, col1W, rowH).fillAndStroke("#FFFFFF", BORDER);
  doc.rect(MARGIN_X + col1W, y, col2W, rowH).fillAndStroke("#FFFFFF", BORDER);

  doc
    .font("Helvetica-Bold")
    .fontSize(9.6)
    .fillColor(BODY_INK)
    .text(label, MARGIN_X + 10, y + 8, { width: col1W - 18, align: "left" });
  doc
    .font("Helvetica")
    .fontSize(9.6)
    .fillColor(BODY_INK)
    .text(val, MARGIN_X + col1W + 10, y + 8, { width: col2W - 18, align: "left" });
});

doc.y = tableY + studentRows.length * rowH + 6;

// Sub-banner directly below table
doc
  .font("Helvetica-Bold")
  .fontSize(11.5)
  .fillColor(ROYAL_BLUE)
  .text("CREDIT CARD TRANSACTION AND FRAUD PATTERN ANALYSIS", MARGIN_X, doc.y, {
    width: CONTENT_W,
    align: "center",
  });

// --- 1. INTRODUCTION ---
addSectionHeading("1. INTRODUCTION");
addParagraph(
  "In banking and digital payment networks, large volumes of credit card transactions are generated continuously across online checkouts, point-of-sale terminals, contactless taps, and mobile wallets. Examining raw payment logs manually is time-consuming and makes it difficult to separate genuine cardholder behavior from fraudulent activity. A structured fraud analytics system converts raw transaction feeds into actionable intelligence through data cleaning, temporal window checks, and visual dashboards."
);
addParagraph(
  "Credit Card Transaction & Fraud Pattern Analysis is an end-to-end banking data analytics project built using Python, Oracle SQL, Power BI, and an interactive web dashboard. It cleans raw payment records, resolves midnight edge cases and duplicate gateway retries, evaluates five interpretable fraud rules (R1\u2013R5), measures Precision and Recall against labelled fraud, and enables interactive exploration with custom CSV upload and PDF/CSV export."
);

// --- 2. PROBLEM STATEMENT ---
addSectionHeading("2. PROBLEM STATEMENT");
addParagraph(
  "Raw credit card transaction datasets are often stored in large CSV logs containing severe class imbalance (over 98% legitimate records), duplicate gateway retry entries that inflate velocity counts, missing or non-positive amounts, and malformed '24:00:00' midnight timestamps. Without systematic cleaning, cross-midnight sliding-window checks, and rule-level evaluation, analysts struggle to detect fraud bursts while avoiding false alarms. The project aims to provide a clean, centralized, and interactive way to detect fraud patterns and support risk decisions."
);

// --- 3. OBJECTIVES ---
addSectionHeading("3. OBJECTIVES");
const objectives = [
  "To clean and standardize raw credit card transaction logs using Python and Pandas, fixing channel casing, '24:00:00' midnight timestamps, invalid amounts, and duplicate double-taps.",
  "To design a normalized Oracle SQL Star Schema (FACT_TRANSACTIONS, FACT_FRAUD_FLAGS, DIM_CARDHOLDER, DIM_MERCHANT, DIM_DATE, DIM_FRAUD_RULE) and Power BI reporting views.",
  "To implement five interpretable fraud rules (R1: Amount Outlier, R2: Cross-Midnight Velocity Burst, R3: Impossible Geo-Velocity, R4: Midnight High-Value CNP, and R5: Card Testing Sequence).",
  "To compare flagged transactions against labelled fraud using Precision, Recall, F1-Score, False Positive Rate, and Prevented Fraud Amount ($).",
  "To analyze hourly fraud rates, midnight edge-window risk surges (23:30\u201300:30), and category-wise fraud distribution.",
  "To build a Power BI dashboard (.pbip/TMDL with DAX measures) and interactive web dashboard with slicers and transaction drill-down.",
  "To allow users to upload custom CSV transaction datasets, inspect flagged records, and export filtered PDF, CSV, and JSON reports.",
];
objectives.forEach((o) => addBullet(o));

// --- 4. SCOPE OF THE PROJECT ---
addSectionHeading("4. SCOPE OF THE PROJECT");
addParagraph(
  "The project focuses on data cleaning, statistical outlier and rule-based fraud detection, Star Schema modeling, and interactive visual reporting on credit card transaction records. It includes raw data generation, Python cleaning and scoring, Oracle SQL DDL/ETL/window-function scripts, a Power BI Project (.pbip) with DAX measures, an interactive web dashboard with manual CSV upload and PDF/CSV/JSON exports, and automated Executive PDF reporting. The system is intended for academic demonstration and fraud pattern analysis; it does not perform real-time card-network authorization blocking. Live Oracle Database execution and compiled .pbix export are outside the hosted environment and are supplied as deployment-ready SQL and native .pbip/TMDL files."
);

// --- 5. DATASET DESCRIPTION ---
addSectionHeading("5. DATASET DESCRIPTION");
addParagraph(
  "The project uses a 90-day synthetic banking dataset covering 2,500 cardholders and 350 merchants across three source files (transactions_raw.csv, cardholders.csv, and merchants.csv) with fields including transaction ID, card ID, card tier, merchant category, timestamp, amount, channel, and fraud label. Out of 50,395 raw records ingested, the cleaning pipeline fixes 200 channel casing issues and 45 '24:00:00' timestamps while removing 357 invalid or duplicate rows (35 missing amounts, 25 non-positive amounts, 179 exact duplicates, and 118 double-taps within 20 seconds). The resulting 50,038 clean records ($14,660,645.68 volume, 800 frauds) are saved as warehouse CSVs for analysis."
);

// --- 6. TECHNOLOGIES USED ---
addSectionHeading("6. TECHNOLOGIES USED");
const techs = [
  "Python: Main programming language used for data generation, cleaning, deduplication, sliding-window rule scoring, PDF reporting, and unit tests.",
  "Pandas & NumPy: Used to load, normalize, transform, compute Z-score/MAD outlier statistics, and summarize transaction data.",
  "Oracle SQL (19c+): Used for Star Schema DDL, SQL*Loader control files, ETL scripts, RANGE INTERVAL velocity queries, LAG/LEAD geo checks, and Power BI views.",
  "Power BI (.pbip / TMDL & DAX): Used to build the dimensional semantic model, Precision/Recall/F1 DAX measures, and multi-page analytics dashboard.",
  "Interactive Web Dashboard (HTML/CSS/SVG/JS): Used to provide live slicers, flagged-row drill-down, manual CSV upload, and PDF/CSV/JSON export.",
  "ReportLab & Matplotlib: Used to generate Star Schema diagrams, analytical charts, and multi-page Executive PDF reports.",
  "Git, GitHub & Netlify: Used for source-code version control, repository hosting, and static web deployment.",
];
techs.forEach((t) => addBullet(t));

// --- 7. SYSTEM METHODOLOGY ---
addSectionHeading("7. SYSTEM METHODOLOGY");
addParagraph("The project follows a sequence of data processing, rule evaluation, and visualization steps:");
const steps = [
  "Data Collection: Generate or ingest raw cardholder, merchant, and credit card transaction CSV files.",
  "Data Cleaning: Load raw CSVs using Pandas, standardize channel names, roll '24:00:00' timestamps forward, drop invalid amounts, and remove exact and <=20s double-tap duplicates.",
  "Feature Engineering: Compute continuous cross-midnight 10-minute/1-hour velocity counts, Haversine geographic jump distances, and cardholder/category Z-scores.",
  "Rule Scoring & Evaluation: Score rules R1\u2013R5, ANY_RULE, and MULTI_RULE against ground-truth labels to compute Precision, Recall, F1-Score, and Prevented Fraud ($).",
  "Warehouse Modeling: Populate Star Schema fact and dimension tables and curated Oracle reporting views.",
  "Visualization & Filtering: Display KPIs, hourly/category charts, and rule confusion breakdowns with interactive slicers in Power BI and the web dashboard.",
  "Reporting & Custom Upload: Support transaction drill-down, manual client-side CSV dataset upload, and filtered PDF, CSV, and JSON exports.",
];
steps.forEach((s, idx) => addNumberedOrLettered(`${idx + 1}.`, s));

// --- 8. MAIN MODULES ---
addSectionHeading("8. MAIN MODULES");
const modules = [
  "A. Data Cleaning & Deduplication Module: Reads raw transaction logs, resolves '24:00:00' midnight strings, drops invalid amounts, and removes gateway double-taps.",
  "B. Fraud Rule Engine Module: Implements R1\u2013R5 statistical, velocity, geo-velocity, midnight CNP, and card-testing rules with ANY_RULE and MULTI_RULE policies.",
  "C. Oracle SQL Star Schema Module: Defines Star Schema DDL tables, SQL*Loader control files, ETL transformations, RANGE/LAG queries, and Power BI views.",
  "D. Dashboard Overview Module: Displays key metrics including total volume, fraud rate, Precision, Recall, F1-Score, and Prevented Fraud Loss ($).",
  "E. Temporal & Midnight Risk Analysis: Shows hourly fraud trends and highlights the 23:30\u201300:30 midnight edge-window surge (24.56% fraud incidence).",
  "F. Category & Rule Matrix Analysis: Compares rule-by-rule Precision/Recall metrics and category-wise flagged versus labelled fraud counts.",
  "G. Flagged Investigation & Data Export: Displays searchable flagged records with a telemetry drill-down modal, manual CSV upload, and filtered PDF/CSV/JSON downloads.",
  "H. Power BI & Automated Reporting Module: Provides the native .pbip/TMDL model with DAX measures, Executive PDF report, and automated unit tests.",
];
modules.forEach((m) => addModuleItem(m));

// --- 9. EXPECTED OUTCOMES ---
addSectionHeading("9. EXPECTED OUTCOMES");
addParagraph(
  "On the 50,038 clean benchmark transactions, the combined rule engine (ANY_RULE) flags 2,044 records against 800 labelled frauds\u2014achieving 96.63% Recall, 37.82% Precision, and $1,086,370.26 in prevented fraud loss (98.41% of gross fraud dollars). Meanwhile, the high-confidence MULTI_RULE policy (>=2 rules) achieves 96.94% Precision with only 12 false positives (0.024% FPR), enabling effective two-tier alert triage. Inside the 23:30\u201300:30 midnight edge window, the rules maintain 89.42% Recall and 84.55% Precision."
);

// --- 10. FUTURE ENHANCEMENTS ---
addSectionHeading("10. FUTURE ENHANCEMENTS");
addParagraph(
  "The project can be extended by connecting a live Oracle Database instance for scheduled automated ETL, integrating supervised machine-learning models (such as XGBoost or LightGBM with SMOTE or focal loss) alongside interpretable rules, incorporating device-fingerprint and travel-itinerary signals to reduce geo-velocity false positives, and adding real-time alert streaming. These features are possible extensions and are not claimed as part of the current completed implementation."
);

// --- 11. CONCLUSION ---
addSectionHeading("11. CONCLUSION");
addParagraph(
  "Credit Card Transaction & Fraud Pattern Analysis demonstrates how raw, imbalanced banking transaction feeds can be transformed into reliable fraud intelligence through disciplined data cleaning, sliding-window checks, and visual analytics. By combining Python, Oracle SQL, Power BI, and an interactive web dashboard with manual CSV upload and PDF/CSV export, the project delivers measurable fraud-loss prevention with minimal customer friction."
);

// --- 12. REFERENCES ---
addSectionHeading("12. REFERENCES");
const refs = [
  ["1.", "Python Documentation \u2014 ", "https://docs.python.org/3/"],
  ["2.", "Pandas Documentation \u2014 ", "https://pandas.pydata.org/docs/"],
  ["3.", "Oracle Database SQL Analytic Functions \u2014 ", "https://docs.oracle.com/en/database/oracle/oracle-database/"],
  ["4.", "Microsoft Power BI Documentation \u2014 ", "https://learn.microsoft.com/power-bi/"],
  ["5.", "ReportLab PDF Documentation \u2014 ", "https://docs.reportlab.com/"],
  ["6.", "Project GitHub Repository \u2014 ", "https://github.com/shivgoyal0307study-afk/credit-card-fraud-pattern-analysis/tree/main"],
  ["7.", "Live Project Dashboard \u2014 ", "https://ccfrauddetector.netlify.app/"],
];

refs.forEach(([num, label, url]) => {
  doc.font("Helvetica").fontSize(9.5);
  const fullText = `${label}${url}`;
  const h = doc.heightOfString(fullText, { width: CONTENT_W - 16, lineGap: 2.5 });
  ensureSpace(h + 4);
  const y = doc.y;
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(num, MARGIN_X + 2, y, { width: 16 });
  doc
    .font("Helvetica")
    .fontSize(9.5)
    .fillColor(BODY_INK)
    .text(label, MARGIN_X + 16, y, { continued: true, width: CONTENT_W - 16, lineGap: 2.5 })
    .fillColor(ROYAL_BLUE)
    .text(url, { link: url, underline: true });
  doc.moveDown(0.22);
});

// --- PAGE FOOTERS ---
const range = doc.bufferedPageRange();
for (let i = 0; i < range.count; i++) {
  doc.switchToPage(i);
  const oldBottom = doc.page.margins.bottom;
  doc.page.margins.bottom = 0;
  doc
    .font("Helvetica")
    .fontSize(8.5)
    .fillColor(MUTED)
    .text(
      `Credit Card Transaction & Fraud Pattern Analysis | Page ${i + 1}`,
      MARGIN_X,
      PAGE_H - 36,
      { width: CONTENT_W, align: "center", lineBreak: false }
    );
  doc.page.margins.bottom = oldBottom;
}

doc.end();

await new Promise((resolve, reject) => {
  stream.on("finish", resolve);
  stream.on("error", reject);
});

console.log(`Generated ${outPath} (${range.count} pages)`);
