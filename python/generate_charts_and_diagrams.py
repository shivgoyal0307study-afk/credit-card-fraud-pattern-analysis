"""
Generates high-resolution Star Schema ER diagram and analytical charts
from processed fraud analytics outputs for documentation and README.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np
import pandas as pd


plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8


def draw_star_schema_diagram(out_path: Path) -> None:
    """Draw clean Star Schema ER diagram for Oracle Warehouse."""
    fig, ax = plt.subplots(figsize=(14.5, 9.6), dpi=180)
    ax.set_xlim(0, 14.5)
    ax.set_ylim(0, 9.6)
    ax.axis("off")
    fig.patch.set_facecolor("#F8FAFC")

    ax.text(
        7.25, 9.15,
        "Oracle SQL Star Schema — Credit Card Fraud & Velocity Warehouse",
        ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A",
    )
    ax.text(
        7.25, 8.8,
        "Grain: One deduplicated, midnight-normalized credit card transaction (FACT_TRANSACTIONS) + rule-level bridge (FACT_FRAUD_FLAGS)",
        ha="center", va="center", fontsize=9.5, color="#475569",
    )

    def draw_table(x: float, y: float, w: float, title: str, header_color: str, cols: list[str]) -> tuple[float, float]:
        row_h = 0.255
        h = 0.56 + len(cols) * row_h + 0.16
        shadow = patches.FancyBboxPatch((x + 0.06, y - 0.06), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", facecolor="#CBD5E1", edgecolor="none", alpha=0.5)
        ax.add_patch(shadow)
        body = patches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.12", facecolor="#FFFFFF", edgecolor="#94A3B8", linewidth=1.2)
        ax.add_patch(body)
        hdr = patches.FancyBboxPatch((x, y + h - 0.45), w, 0.45, boxstyle="round,pad=0.04,rounding_size=0.10", facecolor=header_color, edgecolor=header_color, linewidth=1)
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="center", fontsize=10, fontweight="bold", color="#FFFFFF")
        line_y = y + h - 0.70
        for c in cols:
            weight = "bold" if c.startswith("PK ") or c.startswith("FK ") else "normal"
            col_color = "#1E3A8A" if c.startswith("PK ") else ("#0F766E" if c.startswith("FK ") else "#334155")
            ax.text(x + 0.14, line_y, c, ha="left", va="center", fontsize=8.2, fontweight=weight, color=col_color, family="monospace")
            line_y -= row_h
        return y, h

    # Center: FACT_TRANSACTIONS
    draw_table(
        4.75, 2.55, 4.9,
        "FACT_TRANSACTIONS", "#1E293B",
        [
            "PK transaction_id        VARCHAR2(30)",
            "FK card_id               VARCHAR2(20)",
            "FK merchant_id           VARCHAR2(20)",
            "FK date_key              NUMBER(8)",
            "   txn_ts                TIMESTAMP",
            "   amount                NUMBER(12,2)",
            "   channel               VARCHAR2(20)",
            "   is_card_not_present   NUMBER(1)",
            "   is_midnight_edge_win  NUMBER(1)",
            "   txn_count_10m         NUMBER(5)",
            "   txn_count_1h          NUMBER(5)",
            "   dist_from_prev_km     NUMBER(10,2)",
            "   amount_zscore_card    NUMBER(8,3)",
            "   rules_triggered_count NUMBER(2)",
            "   is_flagged_any_rule   NUMBER(1)",
            "   fraud_risk_score      NUMBER(3)",
            "   is_fraud (labelled)   NUMBER(1)",
        ],
    )

    # Top-left: DIM_CARDHOLDER
    draw_table(
        0.4, 5.65, 3.45,
        "DIM_CARDHOLDER", "#0F766E",
        [
            "PK card_id            VARCHAR2(20)",
            "   customer_id        VARCHAR2(20)",
            "   card_tier          VARCHAR2(15)",
            "   credit_limit       NUMBER(12,2)",
            "   home_city          VARCHAR2(40)",
            "   home_country       VARCHAR2(5)",
            "   account_age_months NUMBER(5)",
        ],
    )

    # Bottom-left: DIM_MERCHANT
    draw_table(
        0.4, 2.05, 3.45,
        "DIM_MERCHANT", "#0369A1",
        [
            "PK merchant_id        VARCHAR2(20)",
            "   merchant_name      VARCHAR2(80)",
            "   mcc_code           VARCHAR2(10)",
            "   merchant_category  VARCHAR2(50)",
            "   merchant_city      VARCHAR2(40)",
            "   merchant_country   VARCHAR2(5)",
            "   is_high_risk_mcc   NUMBER(1)",
        ],
    )

    # Top-right: DIM_DATE
    draw_table(
        10.6, 5.65, 3.45,
        "DIM_DATE", "#4338CA",
        [
            "PK date_key           NUMBER(8)",
            "   date_iso           DATE",
            "   year_num           NUMBER(4)",
            "   quarter_num        NUMBER(1)",
            "   month_name         VARCHAR2(10)",
            "   day_name           VARCHAR2(10)",
            "   is_weekend         NUMBER(1)",
        ],
    )

    # Middle-right: FACT_FRAUD_FLAGS
    draw_table(
        10.6, 3.15, 3.45,
        "FACT_FRAUD_FLAGS (Bridge)", "#B45309",
        [
            "PK flag_id            NUMBER(12)",
            "FK transaction_id     VARCHAR2(30)",
            "FK rule_id            NUMBER(3)",
            "FK date_key           NUMBER(8)",
            "   fraud_risk_score   NUMBER(3)",
            "   is_fraud           NUMBER(1)",
        ],
    )

    # Bottom-right: DIM_FRAUD_RULE
    draw_table(
        10.6, 0.75, 3.45,
        "DIM_FRAUD_RULE", "#BE123C",
        [
            "PK rule_id            NUMBER(3)",
            "   rule_code          VARCHAR2(10)",
            "   rule_name          VARCHAR2(80)",
            "   severity           VARCHAR2(15)",
            "   weight_score       NUMBER(3)",
        ],
    )

    # Connector lines with cardinality annotations
    conn_kw = dict(color="#64748B", linewidth=1.6, arrowstyle="-|>", mutation_scale=13)
    ax.annotate("", xy=(4.75, 6.7), xytext=(3.85, 6.8), arrowprops=conn_kw)
    ax.text(4.30, 6.92, "1 : N", fontsize=8.5, fontweight="bold", color="#0F766E", ha="center")

    ax.annotate("", xy=(4.75, 4.0), xytext=(3.85, 3.4), arrowprops=conn_kw)
    ax.text(4.25, 3.92, "1 : N", fontsize=8.5, fontweight="bold", color="#0369A1", ha="center")

    ax.annotate("", xy=(9.65, 6.65), xytext=(10.6, 6.8), arrowprops=conn_kw)
    ax.text(10.12, 6.92, "N : 1", fontsize=8.5, fontweight="bold", color="#4338CA", ha="center")

    ax.annotate("", xy=(10.6, 4.25), xytext=(9.65, 4.45), arrowprops=conn_kw)
    ax.text(10.12, 4.58, "1 : N", fontsize=8.5, fontweight="bold", color="#B45309", ha="center")

    ax.annotate("", xy=(12.32, 3.10), xytext=(12.32, 2.78), arrowprops=conn_kw)
    ax.text(12.78, 2.94, "N : 1", fontsize=8.5, fontweight="bold", color="#BE123C", ha="center")

    ax.text(
        7.25, 0.25,
        "Oracle Views: VW_PBI_TRANSACTION_FACT  |  VW_PBI_FLAGGED_TRANSACTIONS  |  VW_PBI_RULE_PERFORMANCE  |  VW_PBI_DAILY_KPI_TREND",
        ha="center", va="center", fontsize=8.8, fontweight="bold", color="#1E293B",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#E2E8F0", edgecolor="#94A3B8"),
    )

    plt.tight_layout()
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)


def draw_analytics_dashboard_figure(proc_dir: Path, out_path: Path) -> None:
    """Create 4-panel analytical summary figure from actual processed results."""
    df = pd.read_csv(proc_dir / "transactions_clean.csv")
    eval_df = pd.read_csv(proc_dir / "fraud_rule_evaluation.csv")

    fig, axes = plt.subplots(2, 2, figsize=(15, 10), dpi=160)
    fig.patch.set_facecolor("#F8FAFC")
    fig.suptitle(
        "Credit Card Fraud Pattern Analysis — Rule Performance, Hourly Risk & Channel Exposure",
        fontsize=14, fontweight="bold", color="#0F172A", y=0.98,
    )

    # Panel 1: Precision vs Recall by Rule
    ax1 = axes[0, 0]
    x = np.arange(len(eval_df))
    w = 0.36
    bars1 = ax1.bar(x - w / 2, eval_df["precision"] * 100, width=w, label="Precision (%)", color="#0284C7")
    bars2 = ax1.bar(x + w / 2, eval_df["recall"] * 100, width=w, label="Recall (%)", color="#E11D48")
    ax1.set_xticks(x)
    ax1.set_xticklabels(eval_df["rule_code"], fontsize=9, fontweight="bold")
    ax1.set_ylim(0, 122)
    ax1.set_ylabel("Percentage (%)")
    ax1.set_title("1. Precision vs. Recall Across Fraud Rules & Policies", fontweight="bold", color="#1E293B")
    ax1.legend(loc="upper right", ncol=2, frameon=True, facecolor="white", fontsize=8.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for bar in list(bars1) + list(bars2):
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.5, f"{h:.0f}%", ha="center", va="bottom", fontsize=7.5)

    # Panel 2: Flagged vs Labelled Fraud Count by Rule
    ax2 = axes[0, 1]
    rules_only = eval_df[eval_df["rule_code"].isin(["R1", "R2", "R3", "R4", "R5", "ANY_RULE", "MULTI_RULE"])]
    y_pos = np.arange(len(rules_only))
    ax2.barh(y_pos - 0.18, rules_only["true_positives"], height=0.34, label="True Positives (Flagged & Fraud)", color="#10B981")
    ax2.barh(y_pos + 0.18, rules_only["false_positives"], height=0.34, label="False Positives (Flagged & Legit)", color="#F59E0B")
    ax2.axvline(800, color="#DC2626", linestyle="--", linewidth=1.4, label="Total Labelled Fraud (800)")
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(rules_only["rule_code"], fontweight="bold")
    ax2.invert_yaxis()
    ax2.set_xlabel("Transaction Count")
    ax2.set_title("2. Flagged Counts (TP vs FP) Against Labelled Fraud", fontweight="bold", color="#1E293B")
    ax2.legend(fontsize=8, frameon=True, facecolor="white")
    ax2.grid(axis="x", linestyle="--", alpha=0.4)

    # Panel 3: Hourly Fraud Rate (%) Highlighting Midnight Edge Spike
    ax3 = axes[1, 0]
    hourly = df.groupby("txn_hour").agg(total=("transaction_id", "count"), fraud=("is_fraud", "sum")).reset_index()
    hourly["fraud_rate_pct"] = hourly["fraud"] / hourly["total"] * 100
    colors = ["#BE123C" if h in (23, 0, 1, 2, 3, 4) else "#475569" for h in hourly["txn_hour"]]
    ax3.bar(hourly["txn_hour"], hourly["fraud_rate_pct"], color=colors, alpha=0.9)
    ax3.axvspan(-0.5, 4.5, color="#FECDD3", alpha=0.35, label="Late-Night & Midnight Risk Window")
    ax3.axvspan(22.5, 23.5, color="#FECDD3", alpha=0.35)
    ax3.set_xticks(range(0, 24, 2))
    ax3.set_xlabel("Hour of Day (00 - 23)")
    ax3.set_ylabel("Fraud Rate (%)")
    ax3.set_title("3. Hourly Fraud Rate (%) — Midnight & Late-Night Surge", fontweight="bold", color="#1E293B")
    ax3.legend(frameon=True, facecolor="white")
    ax3.grid(axis="y", linestyle="--", alpha=0.4)

    # Panel 4: Fraud & Flagged Rate by Merchant Category (Top 7)
    ax4 = axes[1, 1]
    cat = (
        df.groupby("merchant_category")
        .agg(fraud=("is_fraud", "sum"), flagged=("is_flagged_any_rule", "sum"))
        .sort_values("fraud", ascending=True)
    )
    yc = np.arange(len(cat))
    ax4.barh(yc - 0.18, cat["fraud"], height=0.34, label="Labelled Fraud", color="#E11D48")
    ax4.barh(yc + 0.18, cat["flagged"], height=0.34, label="Flagged (Any Rule)", color="#3B82F6")
    ax4.set_yticks(yc)
    ax4.set_yticklabels(cat.index, fontsize=8.5)
    ax4.set_xlabel("Transaction Count")
    ax4.set_title("4. Labelled Fraud vs. Flagged Volume by Merchant Category", fontweight="bold", color="#1E293B")
    ax4.legend(frameon=True, facecolor="white")
    ax4.grid(axis="x", linestyle="--", alpha=0.4)

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.savefig(out_path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    img_dir = root / "docs" / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    proc_dir = root / "data" / "processed"

    draw_star_schema_diagram(img_dir / "star_schema_er.png")
    draw_analytics_dashboard_figure(proc_dir, img_dir / "fraud_analysis_charts.png")
    print(f"Generated diagrams in {img_dir}")


if __name__ == "__main__":
    main()
