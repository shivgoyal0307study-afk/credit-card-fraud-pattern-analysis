"""
Generates the Academic Project Synopsis PDF (`reports/Project_Synopsis.pdf`)
formatted cleanly in the ABES Engineering College, Ghaziabad synopsis layout.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

DARK_NAVY = colors.HexColor("#1E3A5F")
ROYAL_BLUE = colors.HexColor("#1D64D8")
BODY_INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#6B7280")
BORDER = colors.HexColor("#D1D5DB")
ROW_TINT = colors.HexColor("#F9FAFB")


def draw_footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawCentredString(
        letter[0] / 2.0,
        0.48 * inch,
        f"Credit Card Transaction & Fraud Pattern Analysis  |  Page {doc.page}",
    )
    canvas.restoreState()


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    out_dir = root / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "Project_Synopsis.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        leftMargin=0.8 * inch,
        rightMargin=0.8 * inch,
        topMargin=0.58 * inch,
        bottomMargin=0.62 * inch,
        title="Project Synopsis - Credit Card Transaction and Fraud Pattern Analysis",
        author="Shiv Kumar",
    )

    styles = getSampleStyleSheet()
    college_style = ParagraphStyle(
        "College", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=14, textColor=DARK_NAVY, alignment=TA_CENTER, spaceAfter=10
    )
    doc_type_style = ParagraphStyle(
        "DocType", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, textColor=ROYAL_BLUE, alignment=TA_CENTER, spaceAfter=10
    )
    proj_title_style = ParagraphStyle(
        "ProjTitle", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=17.5, textColor=DARK_NAVY, alignment=TA_CENTER, leading=21, spaceAfter=8
    )
    domain_style = ParagraphStyle(
        "Domain", parent=styles["Normal"], fontName="Helvetica", fontSize=10, textColor=BODY_INK, alignment=TA_LEFT, spaceAfter=10
    )
    sub_banner_style = ParagraphStyle(
        "SubBanner", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=11.5, textColor=ROYAL_BLUE, alignment=TA_CENTER, spaceBefore=5, spaceAfter=8
    )
    sec_style = ParagraphStyle(
        "SectionHead", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10.8, textColor=ROYAL_BLUE, spaceBefore=8, spaceAfter=4, keepWithNext=True
    )
    body_style = ParagraphStyle(
        "BodyTextJustified", parent=styles["Normal"], fontName="Helvetica", fontSize=9.4, textColor=BODY_INK, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=4.5
    )
    bullet_style = ParagraphStyle(
        "BulletItem", parent=styles["Normal"], fontName="Helvetica", fontSize=9.4, textColor=BODY_INK, leading=13.0, leftIndent=14, firstLineIndent=-10, spaceAfter=3.2
    )
    step_style = ParagraphStyle(
        "StepItem", parent=styles["Normal"], fontName="Helvetica", fontSize=9.4, textColor=BODY_INK, leading=13.0, leftIndent=16, firstLineIndent=-14, spaceAfter=3.2
    )

    story = []

    # Cover Header
    story.append(Paragraph("ABES ENGINEERING COLLEGE, GHAZIABAD", college_style))
    story.append(Paragraph("PROJECT SYNOPSIS", doc_type_style))
    story.append(Paragraph("CREDIT CARD TRANSACTION AND FRAUD<br/>PATTERN ANALYSIS", proj_title_style))
    story.append(Paragraph("Banking and Finance Data Analytics", domain_style))

    student_rows = [
        ["Submitted By", "Shiv Kumar"],
        ["Course", "B.Tech – Computer Science and Engineering"],
        ["College", "ABES Engineering College, Ghaziabad"],
        ["Roll Number", "2500320101073"],
        ["Section", "CSE-32"],
    ]
    tbl = Table(student_rows, colWidths=[1.65 * inch, 5.15 * inch])
    tbl.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.8),
                ("TEXTCOLOR", (0, 0), (-1, -1), BODY_INK),
                ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, ROW_TINT]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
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
            "In modern banking and retail payment networks, millions of credit card authorizations occur across "
            "online checkouts, point-of-sale terminals, contactless taps, and mobile wallets. Because fraudulent "
            "activity represents a tiny fraction of overall transaction volume, detecting unauthorized spending "
            "without inconveniencing genuine cardholders requires disciplined data cleaning, temporal window analysis, "
            "and interpretable risk scoring.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "Credit Card Transaction and Fraud Pattern Analysis is an end-to-end banking analytics solution built "
            "using Python, Oracle SQL, and Power BI. It cleans raw payment logs, resolves midnight timestamp edge "
            "cases and duplicate gateway retries, applies five rule-based and statistical outlier flags (R1–R5), "
            "compares flagged alerts against labelled fraud using Precision and Recall, and surfaces interactive "
            "visuals with manual CSV upload and PDF/CSV export support.",
            body_style,
        )
    )

    # 2. PROBLEM STATEMENT
    story.append(Paragraph("2. PROBLEM STATEMENT", sec_style))
    story.append(
        Paragraph(
            "Raw credit card transaction feeds suffer from three major analytical challenges: severe class imbalance "
            "(where over 98% of transactions are legitimate, making naive accuracy misleading), duplicate retry "
            "records that distort velocity counters, and midnight edge cases such as malformed '24:00:00' strings "
            "and rapid fraud bursts crossing 23:55 to 00:05 across calendar-day boundaries. Without systematic "
            "remediation and multi-rule evaluation, payment teams experience either excessive false declines or "
            "unmitigated fraud losses.",
            body_style,
        )
    )

    # 3. OBJECTIVES
    story.append(Paragraph("3. OBJECTIVES", sec_style))
    objectives = [
        "To clean raw banking transaction logs in Python by standardizing channels, fixing invalid '24:00:00' midnight timestamps, dropping invalid amounts, and removing exact and near-duplicate double-taps.",
        "To design a normalized Oracle SQL Star Schema (FACT_TRANSACTIONS, FACT_FRAUD_FLAGS, DIM_CARDHOLDER, DIM_MERCHANT, DIM_DATE, DIM_FRAUD_RULE) and continuous TIMESTAMP sliding-window velocity queries.",
        "To implement five interpretable fraud rules (R1: Spend Z-Score/MAD Outlier, R2: Cross-Midnight Velocity Burst, R3: Impossible Geo-Velocity, R4: Midnight High-Value CNP, and R5: Card Testing Sequence).",
        "To compare flagged counts against labelled ground-truth fraud and report Precision, Recall, F1-Score, False Positive Rate, and Prevented Fraud Dollars ($).",
        "To build a Power BI semantic model (.pbip/TMDL) and interactive web dashboard with slicers, flagged-transaction drill-down, manual CSV dataset upload, and PDF/CSV/JSON export.",
    ]
    for obj in objectives:
        story.append(Paragraph(f"&bull;  {obj}", bullet_style))

    # 4. SCOPE OF THE PROJECT
    story.append(Paragraph("4. SCOPE OF THE PROJECT", sec_style))
    story.append(
        Paragraph(
            "The project covers synthetic banking data generation, Python data cleaning and statistical scoring, "
            "Oracle SQL Star Schema DDL/ETL/window-function scripts and Power BI views, a Power BI Project (.pbip) "
            "with DAX measures, an interactive zero-backend web dashboard deployed via Netlify with manual CSV upload "
            "and PDF export, automated Executive PDF reporting, and a narrated demo walkthrough. Because a live Oracle "
            "Database server and Power BI Desktop binary compiler are not hosted in the local build environment, the "
            "Oracle SQL scripts are provided ready for deployment and the Power BI project is supplied in native "
            ".pbip/TMDL format alongside the interactive HTML dashboard.",
            body_style,
        )
    )

    # 5. DATASET DESCRIPTION
    story.append(Paragraph("5. DATASET DESCRIPTION", sec_style))
    story.append(
        Paragraph(
            "The primary dataset models 90 days of retail credit card transactions across 2,500 cardholders and "
            "350 merchants (transactions_raw.csv, cardholders.csv, merchants.csv). Out of 50,395 raw transaction "
            "records ingested, the cleaning pipeline fixes 200 channel casing issues and 45 '24:00:00' midnight "
            "rollover strings, drops 60 missing or non-positive amounts, and removes 179 exact duplicates plus "
            "118 near-duplicate double-taps within 20 seconds—producing 50,038 clean transactions ($14,660,645.68 "
            "total volume) with 800 labelled fraud cases (1.60% incidence, 61.55 : 1 imbalance ratio). Users can "
            "also upload custom transaction CSV files manually in both the web dashboard and Python CLI.",
            body_style,
        )
    )

    # 6. TECHNOLOGIES USED
    story.append(Paragraph("6. TECHNOLOGIES USED", sec_style))
    techs = [
        "<b>Python (Pandas, NumPy, Matplotlib, ReportLab, OpenCV, Selenium):</b> Data generation, cleaning, deduplication, sliding-window &amp; outlier rule scoring, PDF reporting, unit testing, and demo video generation.",
        "<b>Oracle SQL (19c+ DDL, SQL*Loader, Window Functions, Views):</b> Star Schema tables, RANGE BETWEEN INTERVAL '10' MINUTE PRECEDING velocity checks, LAG/LEAD geo and card-testing queries, and VW_PBI_* reporting views.",
        "<b>Power BI (.pbip / TMDL / PBIR &amp; DAX):</b> Dimensional semantic model, Precision/Recall/F1 DAX measures, multi-page slicers, and cardholder/merchant drill-down.",
        "<b>Interactive Web Dashboard &amp; Netlify:</b> Self-contained HTML/CSS/SVG/JS preview with live slicers, manual client-side CSV dataset upload, PDF/CSV/JSON export, and static Netlify deployment.",
        "<b>Git &amp; GitHub:</b> Version control and repository hosting for scripts, SQL, Power BI definitions, reports, and documentation.",
    ]
    for t in techs:
        story.append(Paragraph(f"&bull;  {t}", bullet_style))

    # 7. SYSTEM METHODOLOGY
    story.append(Paragraph("7. SYSTEM METHODOLOGY", sec_style))
    steps = [
        "<b>1. Data Ingestion &amp; Normalization:</b> Load raw transaction, cardholder, and merchant CSVs; normalize channel strings and roll invalid '24:00:00' timestamps safely forward to the next day '00:00:00'.",
        "<b>2. Cleansing &amp; Deduplication:</b> Remove NULL/non-positive amounts, deduplicate exact transaction IDs chronologically, and suppress gateway double-taps within 20 seconds.",
        "<b>3. Feature Engineering &amp; Window Checks:</b> Compute continuous cross-midnight 10-minute/1-hour velocity counts, Haversine distance/travel speed, and cardholder spend Z-scores / MCC Modified Z-scores.",
        "<b>4. Rule Evaluation &amp; Comparison:</b> Score rules R1–R5, ANY_RULE, and MULTI_RULE; compute TP, FP, FN, Precision, Recall, F1-Score, and Prevented Fraud Loss ($).",
        "<b>5. Warehouse Modeling &amp; BI Integration:</b> Populate Star Schema warehouse tables and Oracle reporting views consumed by Power BI and the interactive web dashboard.",
        "<b>6. Custom Upload &amp; Reporting:</b> Support manual CSV dataset uploads in-browser and via CLI, with one-click filtered PDF, CSV, and JSON exports.",
    ]
    for s in steps:
        story.append(Paragraph(s, step_style))

    # 8. MAIN MODULES
    story.append(Paragraph("8. MAIN MODULES", sec_style))
    modules = [
        "<b>A. Synthetic Banking Data Generator:</b> Produces realistic imbalanced transactions with injected duplicates and midnight edge cases (generate_dataset.py).",
        "<b>B. Python Cleaning &amp; Fraud Rule Engine:</b> Performs audit logging, deduplication, outlier/velocity feature engineering, and R1–R5 evaluation, including --input CLI support for custom CSVs (fraud_cleaning_and_rules.py).",
        "<b>C. Oracle SQL Warehouse &amp; Window Module:</b> Defines Star Schema DDL, SQL*Loader control files, ETL transformations, RANGE/LAG analytical queries, and Power BI views (sql/*.sql).",
        "<b>D. Power BI &amp; Web Dashboard Module:</b> Provides Executive Overview, Flagged Transaction Drill-Down Modal, Rule Matrix, Data Quality Audit, Manual CSV Upload, and PDF/CSV/JSON Exports (powerbi/, dashboard_preview/index.html).",
        "<b>E. Automated Reporting &amp; Testing Module:</b> Generates Executive PDF reports (build_pdf_report.py), Project Synopsis PDF (build_synopsis_pdf.py), narrated MP4 demo (build_demo_video.py), and unit tests (tests/test_fraud_pipeline.py).",
    ]
    for m in modules:
        story.append(Paragraph(m, bullet_style))

    # 9. EXPECTED OUTCOMES
    story.append(Paragraph("9. EXPECTED OUTCOMES", sec_style))
    story.append(
        Paragraph(
            "On the benchmark 50,038 clean transactions, the combined rule engine (ANY_RULE) flags 2,044 transactions "
            "against 800 labelled frauds—achieving 96.63% Recall, 37.82% Precision, and $1,086,370.26 in prevented "
            "fraud loss (98.41% of gross fraud dollars). Meanwhile, the high-confidence MULTI_RULE policy (>=2 rules) "
            "achieves 96.94% Precision with only 12 false positives (0.024% FPR), enabling a practical two-tier "
            "triage workflow (auto-block vs. 2FA step-up). Inside the 23:30–00:30 midnight edge window, fraud "
            "incidence surges 15x to 24.56%, where the rules maintain 89.42% Recall and 84.55% Precision.",
            body_style,
        )
    )

    # 10. FUTURE ENHANCEMENTS
    story.append(Paragraph("10. FUTURE ENHANCEMENTS", sec_style))
    story.append(
        Paragraph(
            "Future extensions include integrating supervised machine-learning models (XGBoost or LightGBM with SMOTE / "
            "focal loss) alongside interpretable rules, connecting real-time Kafka/Oracle streaming feeds, incorporating "
            "device-fingerprint and travel-itinerary signals to cut R3 geo false positives, and adding scheduled alert "
            "notifications.",
            body_style,
        )
    )

    # 11. CONCLUSION
    story.append(Paragraph("11. CONCLUSION", sec_style))
    story.append(
        Paragraph(
            "Credit Card Transaction and Fraud Pattern Analysis demonstrates a complete, production-oriented banking "
            "analytics workflow across Python, Oracle SQL, and Power BI. By resolving class imbalance evaluation, "
            "duplicate retry inflation, and midnight timestamp edge cases—while allowing analysts to upload custom "
            "CSV datasets and export filtered PDF/CSV reports—the project delivers measurable fraud-loss prevention "
            "with minimal legitimate-customer friction.",
            body_style,
        )
    )

    # 12. REFERENCES
    story.append(Paragraph("12. REFERENCES", sec_style))
    refs = [
        "1. Python 3 &amp; Pandas Documentation — https://docs.python.org/3/  |  https://pandas.pydata.org/docs/",
        "2. Oracle Database SQL Analytic Functions &amp; Windowing — https://docs.oracle.com/en/database/oracle/oracle-database/",
        "3. Microsoft Power BI &amp; TMDL/DAX Documentation — https://learn.microsoft.com/power-bi/",
        "4. ReportLab PDF Library Documentation — https://docs.reportlab.com/",
        "5. Project GitHub Repository — https://github.com/shivgoyal0307study-afk/credit-card-fraud-pattern-analysis",
    ]
    for r in refs:
        story.append(Paragraph(r, step_style))

    doc.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    print(f"Generated Project Synopsis PDF: {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
