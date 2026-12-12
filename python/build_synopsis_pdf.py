"""
Generates the Academic Project Synopsis PDF (`reports/Project_Synopsis.pdf`)
formatted cleanly in the ABES Engineering College, Ghaziabad A4 synopsis layout.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

DARK_NAVY = colors.HexColor("#1E3A5F")
ROYAL_BLUE = colors.HexColor("#1D64D8")
BODY_INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#6B7280")
BORDER = colors.HexColor("#D1D5DB")


def draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawCentredString(
        A4[0] / 2.0,
        36,
        f"Credit Card Transaction & Fraud Pattern Analysis | Page {doc.page}",
    )
    canvas.restoreState()


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out_dir = root / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "Project_Synopsis.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=56,
        rightMargin=56,
        topMargin=46,
        bottomMargin=54,
        title="Project Synopsis - Credit Card Transaction and Fraud Pattern Analysis",
        author="Shiv Goyal",
    )

    styles = getSampleStyleSheet()
    college_style = ParagraphStyle(
        "College", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=14.5, textColor=DARK_NAVY, alignment=TA_CENTER, spaceAfter=12
    )
    doc_type_style = ParagraphStyle(
        "DocType", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, textColor=ROYAL_BLUE, alignment=TA_CENTER, spaceAfter=10
    )
    proj_title_style = ParagraphStyle(
        "ProjTitle", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=18.5, textColor=DARK_NAVY, alignment=TA_CENTER, leading=22, spaceAfter=8
    )
    domain_style = ParagraphStyle(
        "Domain", parent=styles["Normal"], fontName="Helvetica", fontSize=9.8, textColor=BODY_INK, alignment=TA_LEFT, spaceAfter=14
    )
    sub_banner_style = ParagraphStyle(
        "SubBanner", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, textColor=ROYAL_BLUE, alignment=TA_CENTER, spaceBefore=6, spaceAfter=8
    )
    sec_style = ParagraphStyle(
        "SectionHead", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.0, textColor=ROYAL_BLUE, spaceBefore=8, spaceAfter=4, keepWithNext=True
    )
    body_style = ParagraphStyle(
        "BodyTextLeft", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, textColor=BODY_INK, leading=13.5, alignment=TA_LEFT, spaceAfter=5
    )
    bullet_style = ParagraphStyle(
        "BulletItem", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, textColor=BODY_INK, leading=13.2, leftIndent=14, firstLineIndent=-12, spaceAfter=3.5
    )
    step_style = ParagraphStyle(
        "StepItem", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, textColor=BODY_INK, leading=13.2, leftIndent=16, firstLineIndent=-14, spaceAfter=3.5
    )

    story = []

    # Cover Header
    story.append(Paragraph("ABES ENGINEERING COLLEGE, GHAZIABAD", college_style))
    story.append(Paragraph("PROJECT SYNOPSIS", doc_type_style))
    story.append(Paragraph("CREDIT CARD TRANSACTION AND FRAUD<br/>PATTERN ANALYSIS", proj_title_style))
    story.append(Paragraph("Banking &amp; Finance Data Analytics", domain_style))

    student_rows = [
        ["Submitted By", "Shiv Goyal"],
        ["Course", "B.Tech – Computer Science and Engineering"],
        ["College", "ABES Engineering College, Ghaziabad"],
        ["Roll Number", "2500320101072"],
        ["Section", "CSE-32"],
    ]
    content_w = A4[0] - 112
    tbl = Table(student_rows, colWidths=[122, content_w - 122])
    tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.6),
                ("TEXTCOLOR", (0, 0), (-1, -1), BODY_INK),
                ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.6, BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(tbl)
    story.append(Paragraph("CREDIT CARD TRANSACTION AND FRAUD PATTERN ANALYSIS", sub_banner_style))

    # 1. INTRODUCTION
    story.append(Paragraph("1. INTRODUCTION", sec_style))
    story.append(
        Paragraph(
            "In banking and digital payment networks, large volumes of credit card transactions are generated continuously "
            "across online checkouts, point-of-sale terminals, contactless taps, and mobile wallets. Examining raw payment "
            "logs manually is time-consuming and makes it difficult to separate genuine cardholder behavior from fraudulent "
            "activity. A structured fraud analytics system converts raw transaction feeds into actionable intelligence through "
            "data cleaning, temporal window checks, and visual dashboards.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "Credit Card Transaction &amp; Fraud Pattern Analysis is an end-to-end banking data analytics project built using "
            "Python, Oracle SQL, Power BI, and an interactive web dashboard. It cleans raw payment records, resolves "
            "midnight edge cases and duplicate gateway retries, evaluates five interpretable fraud rules (R1–R5), measures "
            "Precision and Recall against labelled fraud, and enables interactive exploration with custom CSV upload and "
            "PDF/CSV export.",
            body_style,
        )
    )

    # 2. PROBLEM STATEMENT
    story.append(Paragraph("2. PROBLEM STATEMENT", sec_style))
    story.append(
        Paragraph(
            "Raw credit card transaction datasets are often stored in large CSV logs containing severe class imbalance (over "
            "98% legitimate records), duplicate gateway retry entries that inflate velocity counts, missing or non-positive "
            "amounts, and malformed '24:00:00' midnight timestamps. Without systematic cleaning, cross-midnight sliding-"
            "window checks, and rule-level evaluation, analysts struggle to detect fraud bursts while avoiding false alarms. "
            "The project aims to provide a clean, centralized, and interactive way to detect fraud patterns and support risk decisions.",
            body_style,
        )
    )

    # 3. OBJECTIVES
    story.append(Paragraph("3. OBJECTIVES", sec_style))
    objectives = [
        "To clean and standardize raw credit card transaction logs using Python and Pandas, fixing channel casing, '24:00:00' midnight timestamps, invalid amounts, and duplicate double-taps.",
        "To design a normalized Oracle SQL Star Schema (FACT_TRANSACTIONS, FACT_FRAUD_FLAGS, DIM_CARDHOLDER, DIM_MERCHANT, DIM_DATE, DIM_FRAUD_RULE) and Power BI reporting views.",
        "To implement five interpretable fraud rules (R1: Amount Outlier, R2: Cross-Midnight Velocity Burst, R3: Impossible Geo-Velocity, R4: Midnight High-Value CNP, and R5: Card Testing Sequence).",
        "To compare flagged transactions against labelled fraud using Precision, Recall, F1-Score, False Positive Rate, and Prevented Fraud Amount ($).",
        "To analyze hourly fraud rates, midnight edge-window risk surges (23:30–00:30), and category-wise fraud distribution.",
        "To build a Power BI dashboard (.pbip/TMDL with DAX measures) and interactive web dashboard with slicers and transaction drill-down.",
        "To allow users to upload custom CSV transaction datasets, inspect flagged records, and export filtered PDF, CSV, and JSON reports.",
    ]
    for obj in objectives:
        story.append(Paragraph(f"&bull;  {obj}", bullet_style))

    # 4. SCOPE OF THE PROJECT
    story.append(Paragraph("4. SCOPE OF THE PROJECT", sec_style))
    story.append(
        Paragraph(
            "The project focuses on data cleaning, statistical outlier and rule-based fraud detection, Star Schema modeling, "
            "and interactive visual reporting on credit card transaction records. It includes raw data generation, Python cleaning "
            "and scoring, Oracle SQL DDL/ETL/window-function scripts, a Power BI Project (.pbip) with DAX measures, an "
            "interactive web dashboard with manual CSV upload and PDF/CSV/JSON exports, and automated Executive PDF "
            "reporting. The system is intended for academic demonstration and fraud pattern analysis; it does not perform "
            "real-time card-network authorization blocking. Live Oracle Database execution and compiled .pbix export are "
            "outside the hosted environment and are supplied as deployment-ready SQL and native .pbip/TMDL files.",
            body_style,
        )
    )

    # 5. DATASET DESCRIPTION
    story.append(Paragraph("5. DATASET DESCRIPTION", sec_style))
    story.append(
        Paragraph(
            "The project uses a 90-day synthetic banking dataset covering 2,500 cardholders and 350 merchants across three "
            "source files (transactions_raw.csv, cardholders.csv, and merchants.csv) with fields including transaction ID, card "
            "ID, card tier, merchant category, timestamp, amount, channel, and fraud label. Out of 50,395 raw records ingested, "
            "the cleaning pipeline fixes 200 channel casing issues and 45 '24:00:00' timestamps while removing 357 invalid or "
            "duplicate rows (35 missing amounts, 25 non-positive amounts, 179 exact duplicates, and 118 double-taps within "
            "20 seconds). The resulting 50,038 clean records ($14,660,645.68 volume, 800 frauds) are saved as warehouse CSVs for analysis.",
            body_style,
        )
    )

    # 6. TECHNOLOGIES USED
    story.append(Paragraph("6. TECHNOLOGIES USED", sec_style))
    techs = [
        "Python: Main programming language used for data generation, cleaning, deduplication, sliding-window rule scoring, PDF reporting, and unit tests.",
        "Pandas &amp; NumPy: Used to load, normalize, transform, compute Z-score/MAD outlier statistics, and summarize transaction data.",
        "Oracle SQL (19c+): Used for Star Schema DDL, SQL*Loader control files, ETL scripts, RANGE INTERVAL velocity queries, LAG/LEAD geo checks, and Power BI views.",
        "Power BI (.pbip / TMDL &amp; DAX): Used to build the dimensional semantic model, Precision/Recall/F1 DAX measures, and multi-page analytics dashboard.",
        "Interactive Web Dashboard (HTML/CSS/SVG/JS): Used to provide live slicers, flagged-row drill-down, manual CSV upload, and PDF/CSV/JSON export.",
        "ReportLab &amp; Matplotlib: Used to generate Star Schema diagrams, analytical charts, and multi-page Executive PDF reports.",
        "Git, GitHub &amp; Netlify: Used for source-code version control, repository hosting, and static web deployment.",
    ]
    for t in techs:
        story.append(Paragraph(f"&bull;  {t}", bullet_style))

    # 7. SYSTEM METHODOLOGY
    story.append(Paragraph("7. SYSTEM METHODOLOGY", sec_style))
    story.append(Paragraph("The project follows a sequence of data processing, rule evaluation, and visualization steps:", body_style))
    steps = [
        "1. Data Collection: Generate or ingest raw cardholder, merchant, and credit card transaction CSV files.",
        "2. Data Cleaning: Load raw CSVs using Pandas, standardize channel names, roll '24:00:00' timestamps forward, drop invalid amounts, and remove exact and <=20s double-tap duplicates.",
        "3. Feature Engineering: Compute continuous cross-midnight 10-minute/1-hour velocity counts, Haversine geographic jump distances, and cardholder/category Z-scores.",
        "4. Rule Scoring &amp; Evaluation: Score rules R1–R5, ANY_RULE, and MULTI_RULE against ground-truth labels to compute Precision, Recall, F1-Score, and Prevented Fraud ($).",
        "5. Warehouse Modeling: Populate Star Schema fact and dimension tables and curated Oracle reporting views.",
        "6. Visualization &amp; Filtering: Display KPIs, hourly/category charts, and rule confusion breakdowns with interactive slicers in Power BI and the web dashboard.",
        "7. Reporting &amp; Custom Upload: Support transaction drill-down, manual client-side CSV dataset upload, and filtered PDF, CSV, and JSON exports.",
    ]
    for s in steps:
        story.append(Paragraph(s, step_style))

    # 8. MAIN MODULES
    story.append(Paragraph("8. MAIN MODULES", sec_style))
    modules = [
        "A. Data Cleaning &amp; Deduplication Module: Reads raw transaction logs, resolves '24:00:00' midnight strings, drops invalid amounts, and removes gateway double-taps.",
        "B. Fraud Rule Engine Module: Implements R1–R5 statistical, velocity, geo-velocity, midnight CNP, and card-testing rules with ANY_RULE and MULTI_RULE policies.",
        "C. Oracle SQL Star Schema Module: Defines Star Schema DDL tables, SQL*Loader control files, ETL transformations, RANGE/LAG queries, and Power BI views.",
        "D. Dashboard Overview Module: Displays key metrics including total volume, fraud rate, Precision, Recall, F1-Score, and Prevented Fraud Loss ($).",
        "E. Temporal &amp; Midnight Risk Analysis: Shows hourly fraud trends and highlights the 23:30–00:30 midnight edge-window surge (24.56% fraud incidence).",
        "F. Category &amp; Rule Matrix Analysis: Compares rule-by-rule Precision/Recall metrics and category-wise flagged versus labelled fraud counts.",
        "G. Flagged Investigation &amp; Data Export: Displays searchable flagged records with a telemetry drill-down modal, manual CSV upload, and filtered PDF/CSV/JSON downloads.",
        "H. Power BI &amp; Automated Reporting Module: Provides the native .pbip/TMDL model with DAX measures, Executive PDF report, and automated unit tests.",
    ]
    for m in modules:
        story.append(Paragraph(m, body_style))

    # 9. EXPECTED OUTCOMES
    story.append(Paragraph("9. EXPECTED OUTCOMES", sec_style))
    story.append(
        Paragraph(
            "On the 50,038 clean benchmark transactions, the combined rule engine (ANY_RULE) flags 2,044 records against 800 "
            "labelled frauds—achieving 96.63% Recall, 37.82% Precision, and $1,086,370.26 in prevented fraud loss (98.41% of "
            "gross fraud dollars). Meanwhile, the high-confidence MULTI_RULE policy (>=2 rules) achieves 96.94% Precision with "
            "only 12 false positives (0.024% FPR), enabling effective two-tier alert triage. Inside the 23:30–00:30 midnight "
            "edge window, the rules maintain 89.42% Recall and 84.55% Precision.",
            body_style,
        )
    )

    # 10. FUTURE ENHANCEMENTS
    story.append(Paragraph("10. FUTURE ENHANCEMENTS", sec_style))
    story.append(
        Paragraph(
            "The project can be extended by connecting a live Oracle Database instance for scheduled automated ETL, "
            "integrating supervised machine-learning models (such as XGBoost or LightGBM with SMOTE or focal loss) "
            "alongside interpretable rules, incorporating device-fingerprint and travel-itinerary signals to reduce geo-velocity "
            "false positives, and adding real-time alert streaming. These features are possible extensions and are not claimed "
            "as part of the current completed implementation.",
            body_style,
        )
    )

    # 11. CONCLUSION
    story.append(Paragraph("11. CONCLUSION", sec_style))
    story.append(
        Paragraph(
            "Credit Card Transaction &amp; Fraud Pattern Analysis demonstrates how raw, imbalanced banking transaction feeds "
            "can be transformed into reliable fraud intelligence through disciplined data cleaning, sliding-window checks, and "
            "visual analytics. By combining Python, Oracle SQL, Power BI, and an interactive web dashboard with manual CSV "
            "upload and PDF/CSV export, the project delivers measurable fraud-loss prevention with minimal customer friction.",
            body_style,
        )
    )

    # 12. REFERENCES
    story.append(Paragraph("12. REFERENCES", sec_style))
    refs = [
        ("1.", "Python Documentation — ", "https://docs.python.org/3/"),
        ("2.", "Pandas Documentation — ", "https://pandas.pydata.org/docs/"),
        ("3.", "Oracle Database SQL Analytic Functions — ", "https://docs.oracle.com/en/database/oracle/oracle-database/"),
        ("4.", "Microsoft Power BI Documentation — ", "https://learn.microsoft.com/power-bi/"),
        ("5.", "ReportLab PDF Documentation — ", "https://docs.reportlab.com/"),
        ("6.", "Project GitHub Repository — ", "https://github.com/shivgoyal0307study-afk/credit-card-fraud-pattern-analysis/tree/main"),
        ("7.", "Live Project Dashboard — ", "https://ccfrauddetector.netlify.app/"),
    ]
    for num, label, url in refs:
        story.append(
            Paragraph(
                f'{num} {label}<a href="{url}" color="#1D64D8"><u>{url}</u></a>',
                step_style,
            )
        )

    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    print(f"Generated Project Synopsis PDF: {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
