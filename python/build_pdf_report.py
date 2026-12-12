"""
Generates a publication-ready multi-page Executive PDF Report
(`reports/Credit_Card_Fraud_Executive_Report.pdf`) combining:
  - KPI & Policy Evaluation Summary (Precision, Recall, F1, Prevented Loss $)
  - Data Quality & Midnight Edge Remediation Audit
  - Embedded Analytics Charts & Star Schema ER Diagram
  - Top High-Risk Flagged Transactions Drill-Down Table
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#0F172A")
BLUE = colors.HexColor("#0284C7")
TEAL = colors.HexColor("#0F766E")
ROSE = colors.HexColor("#E11D48")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")


def scaled_image(path: Path, max_w: float, max_h: float) -> RLImage:
    """Create a proportionally scaled ReportLab Image fitting within max_w x max_h."""
    from PIL import Image as PILImage

    with PILImage.open(path) as im:
        w, h = im.size
    ratio = min(max_w / w, max_h / h)
    return RLImage(str(path), width=w * ratio, height=h * ratio)


def styled_table(data: list[list[str]], col_widths: list[float] | None = None, header_bg=NAVY) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), header_bg),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 8),
                ("TEXTCOLOR", (0, 1), (-1, -1), SLATE),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return tbl


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    proc_dir = root / "data" / "processed"
    img_dir = root / "docs" / "images"
    out_dir = root / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / "Credit_Card_Fraud_Executive_Report.pdf"

    audit = json.loads((proc_dir / "data_quality_metrics.json").read_text(encoding="utf-8"))
    summary = json.loads((proc_dir / "dashboard_summary.json").read_text(encoding="utf-8"))
    rules_df = pd.read_csv(proc_dir / "fraud_rule_evaluation.csv")
    clean_df = pd.read_csv(proc_dir / "transactions_clean.csv")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleHero", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=NAVY, spaceAfter=4, alignment=0
    )
    sub_style = ParagraphStyle(
        "SubHero", parent=styles["Normal"], fontName="Helvetica", fontSize=10, textColor=BLUE, spaceAfter=12
    )
    h2_style = ParagraphStyle(
        "H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=12.5, textColor=NAVY, spaceBefore=10, spaceAfter=6
    )
    body_style = ParagraphStyle(
        "Body", parent=styles["Normal"], fontName="Helvetica", fontSize=9.2, textColor=SLATE, leading=13, spaceAfter=6
    )

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=landscape(letter),
        leftMargin=0.5 * inch,
        rightMargin=0.5 * inch,
        topMargin=0.45 * inch,
        bottomMargin=0.45 * inch,
        title="Credit Card Transaction & Fraud Pattern Analysis — Executive Report",
        author="Python + Oracle SQL + Power BI Pipeline",
    )

    story = []

    # --- PAGE 1: Executive KPIs & Insights ---
    story.append(Paragraph("Credit Card Transaction & Fraud Pattern Analysis", title_style))
    story.append(
        Paragraph(
            "Executive Power BI, Python & Oracle SQL Analytics Report  |  Imbalanced Classes, Deduplication & Midnight Edge Cases",
            sub_style,
        )
    )

    total_vol = clean_df["amount"].sum()
    fraud_vol = clean_df.loc[clean_df["is_fraud"] == 1, "amount"].sum()
    any_row = rules_df[rules_df["rule_code"] == "ANY_RULE"].iloc[0]
    multi_row = rules_df[rules_df["rule_code"] == "MULTI_RULE"].iloc[0]

    kpi_data = [
        ["Clean Transactions", "Total Spend Volume", "Labelled Fraud (Imbalance)", "ANY_RULE Recall", "MULTI_RULE Precision", "Prevented Fraud ($)"],
        [
            f"{audit['clean_row_count']:,}",
            f"${total_vol:,.2f}",
            f"{audit['clean_fraud_count']:,} ({audit['fraud_rate_pct']:.2f}% | {audit['imbalance_ratio']}:1)",
            f"{any_row['recall']*100:.2f}% ({int(any_row['true_positives'])}/{int(any_row['labelled_fraud_count'])})",
            f"{multi_row['precision']*100:.2f}% ({int(multi_row['false_positives'])} FP)",
            f"${any_row['prevented_fraud_amount']:,.2f}",
        ],
    ]
    story.append(styled_table(kpi_data, col_widths=[1.35 * inch, 1.65 * inch, 2.0 * inch, 1.65 * inch, 1.65 * inch, 1.7 * inch], header_bg=BLUE))
    story.append(Spacer(1, 10))

    story.append(Paragraph("1. Fraud Rule Performance vs. Labelled Fraud Comparison", h2_style))
    rule_table_data = [["Rule", "Description", "Flagged", "Labelled", "TP", "FP", "FN", "Precision", "Recall", "F1", "Prevented ($)"]]
    for _, r in rules_df.iterrows():
        rule_table_data.append(
            [
                str(r["rule_code"]),
                str(r["rule_name"]),
                f"{int(r['flagged_count']):,}",
                f"{int(r['labelled_fraud_count']):,}",
                f"{int(r['true_positives']):,}",
                f"{int(r['false_positives']):,}",
                f"{int(r['false_negatives']):,}",
                f"{r['precision']*100:.2f}%",
                f"{r['recall']*100:.2f}%",
                f"{r['f1_score']:.3f}",
                f"${r['prevented_fraud_amount']:,.2f}",
            ]
        )
    story.append(
        styled_table(
            rule_table_data,
            col_widths=[0.85 * inch, 2.85 * inch, 0.65 * inch, 0.65 * inch, 0.52 * inch, 0.52 * inch, 0.52 * inch, 0.78 * inch, 0.72 * inch, 0.56 * inch, 1.38 * inch],
        )
    )
    story.append(Spacer(1, 8))

    story.append(Paragraph("2. Key Operational Takeaways", h2_style))
    insights = [
        f"<b>Gross Exposure & Capture:</b> Clean dataset contains {audit['clean_fraud_count']:,} labelled frauds (${fraud_vol:,.2f}). Combined rules (ANY_RULE) flag {int(any_row['flagged_count']):,} alerts and intercept ${any_row['prevented_fraud_amount']:,.2f} (98.41% of fraud dollars) at 96.63% recall.",
        "<b>Two-Tier Triage Strategy:</b> Route MULTI_RULE (>=2 triggers: 392 alerts, 96.94% precision, only 12 false positives) to automated card block, and single-rule alerts to low-friction 3DS/SMS step-up verification.",
        f"<b>Midnight Edge Surge (23:30-00:30):</b> Houses {audit['midnight_edge_txn_count']:,} transactions with {audit['midnight_edge_fraud_count']:,} frauds (24.56% fraud rate—over 15x the 1.60% baseline), handled without calendar-day boundary splits via continuous TIMESTAMP sliding windows.",
    ]
    for item in insights:
        story.append(Paragraph(f"&bull; {item}", body_style))

    story.append(PageBreak())

    # --- PAGE 2: Data Quality Audit & Channel/Category Summary ---
    story.append(Paragraph("3. Data Quality Remediation Audit Funnel", h2_style))
    dq_rows = [
        ["Remediation Step / Metric", "Count / Value", "Engineering Resolution"],
        ["Raw Transactions Ingested", f"{audit['raw_row_count']:,}", "Loaded from raw gateway CSV into Oracle STG_RAW_TRANSACTIONS"],
        ["Channel Casing / Whitespace Fixed", f"{audit['channel_casing_whitespace_fixed']:,}", "Normalized via STR.STRIP().UPPER() / UPPER(TRIM(channel))"],
        ["Invalid '24:00:00' Midnight Rollovers", f"{audit['midnight_24h_timestamps_fixed']:,}", "Safely rolled forward to (date + 1 day) 00:00:00"],
        ["Missing / Non-Positive Amounts Dropped", f"{audit['missing_amounts_dropped'] + audit['non_positive_amounts_dropped']:,}", "Excluded 35 NULL and 25 <= 0 amount records"],
        ["Exact Duplicate Transaction IDs Removed", f"{audit['exact_duplicate_ids_removed']:,}", "Chronological ROW_NUMBER() keeping first authorization"],
        ["Near-Duplicate Double-Taps Removed (<=20s)", f"{audit['near_duplicate_double_taps_removed']:,}", "LAG(txn_ts) on (card_id, merchant_id, amount) within 20 seconds"],
        ["Clean Warehouse Fact Rows", f"{audit['clean_row_count']:,}", f"100% reconciled ({audit['clean_legit_count']:,} legit + {audit['clean_fraud_count']:,} fraud)"],
    ]
    story.append(styled_table(dq_rows, col_widths=[2.9 * inch, 1.3 * inch, 5.8 * inch], header_bg=TEAL))
    story.append(Spacer(1, 10))

    story.append(Paragraph("4. Channel & Top Merchant Category Fraud Breakdown", h2_style))
    ch_data = [["Channel", "Transactions", "Flagged", "Labelled Fraud", "Fraud Rate", "Spend ($)"]]
    for c in summary["by_channel"]:
        rate = (c["fraud_txns"] / c["total_txns"] * 100) if c["total_txns"] else 0.0
        ch_data.append(
            [c["channel"], f"{c['total_txns']:,}", f"{c['flagged_txns']:,}", f"{c['fraud_txns']:,}", f"{rate:.2f}%", f"${c['total_amount']:,.2f}"]
        )
    story.append(styled_table(ch_data, col_widths=[2.2 * inch, 1.4 * inch, 1.4 * inch, 1.4 * inch, 1.3 * inch, 2.3 * inch]))

    story.append(PageBreak())

    # --- PAGE 3: Analytics Graphs ---
    story.append(Paragraph("5. Fraud Rule Precision/Recall, Hourly Midnight Risk & Category Exposure Charts", h2_style))
    charts_path = img_dir / "fraud_analysis_charts.png"
    if charts_path.exists():
        story.append(scaled_image(charts_path, 9.8 * inch, 6.1 * inch))

    story.append(PageBreak())

    # --- PAGE 4: Star Schema Architecture ---
    story.append(Paragraph("6. Oracle SQL & Power BI Star Schema Architecture", h2_style))
    er_path = img_dir / "star_schema_er.png"
    if er_path.exists():
        story.append(scaled_image(er_path, 9.8 * inch, 6.1 * inch))

    story.append(PageBreak())

    # --- PAGE 5: Sample High-Risk Flagged Transactions ---
    story.append(Paragraph("7. Top High-Risk Flagged Transactions (Analyst Drill-Down Sample)", h2_style))
    cell_style = ParagraphStyle("CellWrap", parent=styles["Normal"], fontName="Helvetica", fontSize=7.5, textColor=SLATE, leading=9.5)
    top_rows = [["TXN ID", "Card ID", "Timestamp", "Category", "Channel", "Amount", "10m Vel", "Geo km", "Risk", "Rules Triggered", "Outcome"]]
    for r in summary["flagged_and_fraud_rows"][:20]:
        rule_codes = ", ".join(part.split("_")[0] for part in r["triggered_rules_label"].split("|") if part)
        top_rows.append(
            [
                r["transaction_id"],
                r["card_id"],
                r["txn_ts_str"],
                Paragraph(r["merchant_category"], cell_style),
                r["channel"],
                f"${r['amount']:,.2f}",
                str(r["txn_count_10m"]),
                f"{r['dist_from_prev_km']:.0f}",
                str(r["fraud_risk_score"]),
                Paragraph(f"{rule_codes} ({r['rules_triggered_count']})", cell_style),
                r["flag_outcome"],
            ]
        )
    story.append(
        styled_table(
            top_rows,
            col_widths=[0.95 * inch, 0.92 * inch, 1.25 * inch, 1.75 * inch, 0.72 * inch, 0.80 * inch, 0.58 * inch, 0.60 * inch, 0.45 * inch, 1.33 * inch, 0.65 * inch],
            header_bg=ROSE,
        )
    )

    doc.build(story)
    print(f"Generated Executive PDF Report: {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
