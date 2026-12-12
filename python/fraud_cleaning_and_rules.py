"""
Credit Card Transaction Cleaning, Outlier Detection & Fraud Rule Engine
=====================================================================
1. Cleans raw transaction logs:
   - Handles '24:00:00' midnight rollover timestamps safely
   - Drops corrupt missing/non-positive amounts
   - Removes exact duplicate transaction_ids and near-duplicate double-taps
   - Standardizes channel strings
2. Engineers behavioral, temporal, and geospatial features:
   - Cross-midnight sliding time windows (10-minute and 1-hour velocity)
   - Haversine geo-distance & implied travel speed from previous transaction
   - Cardholder-level rolling baseline & Modified Z-score (MAD) outliers
3. Implements 5 rule-based fraud flags + composite risk scoring:
   - R1: High-Amount Statistical Outlier (Z-Score / MAD)
   - R2: Rapid Velocity Burst (>= 3 txns in 10 mins, cross-midnight safe)
   - R3: Impossible Geo-Velocity (> 500 km within 60 mins)
   - R4: Midnight High-Value Card-Not-Present at High-Risk MCC
   - R5: Card-Testing Micro-Probe & Cashout Pair Sequence
4. Compares flagged counts against labelled fraud (`is_fraud`) and outputs
   Precision, Recall, F1-Score, FPR, and warehouse-ready CSVs.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def haversine_km(lat1: np.ndarray, lon1: np.ndarray, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    """Vectorized Haversine great-circle distance in kilometers."""
    r = 6371.0
    lat1_rad = np.radians(lat1)
    lon1_rad = np.radians(lon1)
    lat2_rad = np.radians(lat2)
    lon2_rad = np.radians(lon2)
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon / 2.0) ** 2
    c = 2.0 * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))
    return r * c


def parse_midnight_safe_timestamps(ts_series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """
    Parse timestamps safely, converting invalid 'YYYY-MM-DD 24:00:00' strings
    to the next calendar day at '00:00:00'.
    """
    raw_str = ts_series.astype(str).str.strip()
    is_24h = raw_str.str.endswith(" 24:00:00")
    normalized = raw_str.copy()

    if is_24h.any():
        date_part = pd.to_datetime(raw_str[is_24h].str.slice(0, 10), format="%Y-%m-%d")
        rolled_next_day = (date_part + pd.Timedelta(days=1)).dt.strftime("%Y-%m-%d 00:00:00")
        normalized.loc[is_24h] = rolled_next_day

    parsed = pd.to_datetime(normalized, format="%Y-%m-%d %H:%M:%S", errors="coerce")
    return parsed, is_24h


def clean_transactions(
    df_raw: pd.DataFrame,
    cardholders: pd.DataFrame,
    merchants: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Execute data-quality remediation and record exact audit statistics."""
    audit: dict[str, Any] = {
        "raw_row_count": int(len(df_raw)),
        "raw_fraud_count": int(df_raw["is_fraud"].sum()),
    }

    df = df_raw.copy()

    # 1. Channel standardization
    raw_channels = df["channel"].astype(str)
    standardized_channels = raw_channels.str.strip().str.upper()
    audit["channel_casing_whitespace_fixed"] = int((raw_channels != standardized_channels).sum())
    df["channel"] = standardized_channels

    # 2. Midnight '24:00:00' timestamp normalization
    parsed_ts, is_24h_fixed = parse_midnight_safe_timestamps(df["txn_timestamp"])
    audit["midnight_24h_timestamps_fixed"] = int(is_24h_fixed.sum())
    df["txn_ts"] = parsed_ts
    df["was_midnight_24h_fixed"] = is_24h_fixed.astype(int)

    invalid_ts_mask = df["txn_ts"].isna()
    audit["invalid_timestamps_dropped"] = int(invalid_ts_mask.sum())
    df = df[~invalid_ts_mask].copy()

    # 3. Missing / non-positive amount cleanup
    missing_amt_mask = df["amount"].isna()
    audit["missing_amounts_dropped"] = int(missing_amt_mask.sum())
    df = df[~missing_amt_mask].copy()

    non_pos_amt_mask = df["amount"] <= 0
    audit["non_positive_amounts_dropped"] = int(non_pos_amt_mask.sum())
    df = df[~non_pos_amt_mask].copy()

    # 4. Exact duplicate transaction_id removal
    df = df.sort_values(["txn_ts", "transaction_id"]).reset_index(drop=True)
    exact_dup_mask = df.duplicated(subset=["transaction_id"], keep="first")
    audit["exact_duplicate_ids_removed"] = int(exact_dup_mask.sum())
    df = df[~exact_dup_mask].copy()

    # 5. Near-duplicate double-tap removal (same card, merchant, amount within <= 20 sec)
    df = df.sort_values(["card_id", "merchant_id", "amount", "txn_ts"]).reset_index(drop=True)
    prev_ts_same = df.groupby(["card_id", "merchant_id", "amount"])["txn_ts"].shift(1)
    gap_sec = (df["txn_ts"] - prev_ts_same).dt.total_seconds()
    near_dup_mask = gap_sec.notna() & (gap_sec <= 20.0)
    audit["near_duplicate_double_taps_removed"] = int(near_dup_mask.sum())
    df = df[~near_dup_mask].copy()

    # Fill optional columns cleanly when processing a standalone custom CSV upload
    if "is_fraud" not in df.columns:
        df["is_fraud"] = 0
    df["is_fraud"] = pd.to_numeric(df["is_fraud"], errors="coerce").fillna(0).astype(int)
    if "fraud_scenario" not in df.columns:
        df["fraud_scenario"] = np.where(df["is_fraud"] == 1, "LABELLED_FRAUD", "LEGIT")
    if "currency" not in df.columns:
        df["currency"] = "USD"
    if "channel" not in df.columns:
        df["channel"] = "ONLINE"
    if "is_card_not_present" not in df.columns:
        df["is_card_not_present"] = df["channel"].astype(str).str.upper().str.contains("ONLINE").astype(int)
    if "txn_city" not in df.columns:
        df["txn_city"] = "Unknown"
    if "txn_country" not in df.columns:
        df["txn_country"] = "US"
    if "txn_lat" not in df.columns:
        df["txn_lat"] = 40.7128
    if "txn_lon" not in df.columns:
        df["txn_lon"] = -74.0060
    if "txn_timestamp" not in df.columns and "txn_ts" in df.columns:
        df["txn_timestamp"] = df["txn_ts"]

    # Merge cardholder & merchant metadata (with safe fallbacks for unknown IDs in custom CSVs)
    df = df.merge(
        cardholders[["card_id", "customer_id", "card_tier", "credit_limit", "home_city", "home_country"]],
        on="card_id",
        how="left",
        suffixes=("_tx", ""),
    )
    if "card_tier_tx" in df.columns:
        df["card_tier"] = df["card_tier"].fillna(df["card_tier_tx"])
        df.drop(columns=["card_tier_tx"], inplace=True)
    df["customer_id"] = df["customer_id"].fillna("CUST_" + df["card_id"].astype(str))
    df["card_tier"] = df["card_tier"].fillna("CLASSIC")
    df["credit_limit"] = df["credit_limit"].fillna(10000.0)
    df["home_city"] = df["home_city"].fillna(df["txn_city"])
    df["home_country"] = df["home_country"].fillna(df["txn_country"])

    df = df.merge(
        merchants[["merchant_id", "merchant_name", "mcc_code", "merchant_category", "is_high_risk_mcc", "cat_mean_amt", "cat_std_amt"]],
        on="merchant_id",
        how="left",
        suffixes=("_tx", ""),
    )
    if "merchant_category_tx" in df.columns:
        df["merchant_category"] = df["merchant_category"].fillna(df["merchant_category_tx"])
        df.drop(columns=["merchant_category_tx"], inplace=True)
    if "is_high_risk_mcc_tx" in df.columns:
        df["is_high_risk_mcc"] = df["is_high_risk_mcc"].fillna(df["is_high_risk_mcc_tx"])
        df.drop(columns=["is_high_risk_mcc_tx"], inplace=True)
    high_risk_cats = {
        "Online Gaming & Betting", "Jewelry & Luxury Goods", "Electronics & Appliances",
        "Airlines & Travel", "Crypto & Wire Transfers",
    }
    df["merchant_name"] = df["merchant_name"].fillna("Merchant " + df["merchant_id"].astype(str))
    df["mcc_code"] = df["mcc_code"].fillna("5999")
    df["merchant_category"] = df["merchant_category"].fillna("General Retail")
    df["is_high_risk_mcc"] = df["is_high_risk_mcc"].fillna(
        df["merchant_category"].isin(high_risk_cats).astype(int)
    ).astype(int)
    df["cat_mean_amt"] = df["cat_mean_amt"].fillna(df["amount"].median())
    df["cat_std_amt"] = df["cat_std_amt"].fillna(max(1.0, float(df["amount"].std() or 50.0)))

    # Sort chronologically per card for window feature computation
    df = df.sort_values(["card_id", "txn_ts", "transaction_id"]).reset_index(drop=True)

    # Temporal features including midnight edge-case indicator (23:30 - 00:30)
    df["txn_date"] = df["txn_ts"].dt.strftime("%Y-%m-%d")
    df["txn_hour"] = df["txn_ts"].dt.hour
    df["txn_minute"] = df["txn_ts"].dt.minute
    secs_of_day = df["txn_hour"] * 3600 + df["txn_minute"] * 60 + df["txn_ts"].dt.second
    df["is_midnight_edge_window"] = ((secs_of_day >= 23 * 3600 + 1800) | (secs_of_day <= 1800)).astype(int)
    df["is_late_night_window"] = ((secs_of_day >= 23 * 3600 + 1800) | (secs_of_day <= 4 * 3600 + 1800)).astype(int)

    audit["clean_row_count"] = int(len(df))
    audit["clean_fraud_count"] = int(df["is_fraud"].sum())
    audit["clean_legit_count"] = int((df["is_fraud"] == 0).sum())
    audit["fraud_rate_pct"] = round(float(df["is_fraud"].mean() * 100.0), 4)
    audit["imbalance_ratio"] = round(float((df["is_fraud"] == 0).sum() / max(1, df["is_fraud"].sum())), 2)
    audit["midnight_edge_txn_count"] = int(df["is_midnight_edge_window"].sum())
    audit["midnight_edge_fraud_count"] = int(df.loc[df["is_midnight_edge_window"] == 1, "is_fraud"].sum())

    return df, audit


def compute_sliding_velocity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute cross-midnight sliding 10-minute and 1-hour velocity counts/sums
    using exact epoch seconds (two-pointer scan per card_id).
    """
    n = len(df)
    cnt_10m = np.ones(n, dtype=np.int32)
    cnt_1h = np.ones(n, dtype=np.int32)
    sum_1h = df["amount"].to_numpy(dtype=np.float64).copy()

    epochs = (df["txn_ts"].astype("int64") // 10**9).to_numpy()
    amounts = df["amount"].to_numpy(dtype=np.float64)
    card_ids = df["card_id"].to_numpy()

    start_idx = 0
    while start_idx < n:
        end_idx = start_idx + 1
        card = card_ids[start_idx]
        while end_idx < n and card_ids[end_idx] == card:
            end_idx += 1

        left_10m = start_idx
        left_1h = start_idx
        running_sum_1h = 0.0

        for right in range(start_idx, end_idx):
            t_cur = epochs[right]
            running_sum_1h += amounts[right]

            while epochs[left_10m] < t_cur - 600:
                left_10m += 1
            while epochs[left_1h] < t_cur - 3600:
                running_sum_1h -= amounts[left_1h]
                left_1h += 1

            cnt_10m[right] = right - left_10m + 1
            cnt_1h[right] = right - left_1h + 1
            sum_1h[right] = round(running_sum_1h, 2)

        start_idx = end_idx

    df["txn_count_10m"] = cnt_10m
    df["txn_count_1h"] = cnt_1h
    df["amt_sum_1h"] = sum_1h
    return df


def apply_fraud_rules_and_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """Apply statistical outlier detection and 5 rule-based fraud indicators."""
    df = compute_sliding_velocity(df)

    # Prior transaction attributes (LAG / LEAD per card)
    g = df.groupby("card_id", sort=False)
    df["prev_txn_ts"] = g["txn_ts"].shift(1)
    df["prev_amount"] = g["amount"].shift(1)
    df["prev_lat"] = g["txn_lat"].shift(1)
    df["prev_lon"] = g["txn_lon"].shift(1)
    df["prev_country"] = g["txn_country"].shift(1)

    df["next_txn_ts"] = g["txn_ts"].shift(-1)
    df["next_amount"] = g["amount"].shift(-1)
    df["next_is_cnp"] = g["is_card_not_present"].shift(-1)

    df["mins_since_prev_txn"] = (df["txn_ts"] - df["prev_txn_ts"]).dt.total_seconds() / 60.0
    df["mins_to_next_txn"] = (df["next_txn_ts"] - df["txn_ts"]).dt.total_seconds() / 60.0

    # Geo distance from previous transaction
    has_prev = df["prev_lat"].notna()
    dist_km = np.zeros(len(df), dtype=np.float64)
    dist_km[has_prev] = haversine_km(
        df.loc[has_prev, "prev_lat"].to_numpy(),
        df.loc[has_prev, "prev_lon"].to_numpy(),
        df.loc[has_prev, "txn_lat"].to_numpy(),
        df.loc[has_prev, "txn_lon"].to_numpy(),
    )
    df["dist_from_prev_km"] = np.round(dist_km, 2)

    # Cardholder historical mean/std & global category Modified Z-Score (MAD)
    card_stats = df.groupby("card_id")["amount"].agg(["mean", "std", "count"]).rename(
        columns={"mean": "card_mean_amt", "std": "card_std_amt", "count": "card_txn_count"}
    )
    df = df.merge(card_stats, on="card_id", how="left")
    df["card_std_amt"] = df["card_std_amt"].fillna(df["cat_std_amt"]).clip(lower=25.0)

    df["amount_zscore_card"] = np.round((df["amount"] - df["card_mean_amt"]) / df["card_std_amt"], 3)

    # Category-level Modified Z-Score using Median & MAD
    cat_med = df.groupby("mcc_code")["amount"].transform("median")
    cat_mad = df.groupby("mcc_code")["amount"].transform(lambda s: np.median(np.abs(s - np.median(s)))).clip(lower=15.0)
    df["amount_mod_zscore_mcc"] = np.round(0.6745 * (df["amount"] - cat_med) / cat_mad, 3)

    # ------------------------------------------------------------------
    # Rule 1: High-Amount Statistical Outlier (Card Z-Score or MAD Outlier)
    # ------------------------------------------------------------------
    df["rule_r1_amount_outlier"] = (
        (
            ((df["card_txn_count"] >= 5) & (df["amount_zscore_card"] >= 3.2) & (df["amount"] >= 750.0))
            | ((df["amount_mod_zscore_mcc"] >= 5.5) & (df["amount"] >= 1100.0))
        )
    ).astype(int)

    # ------------------------------------------------------------------
    # Rule 2: Rapid Velocity Burst (>= 3 txns in 10-min rolling window)
    # ------------------------------------------------------------------
    # Note: Window count operates continuously across midnight (23:55 -> 00:05).
    # Flag burst rows once card has >=3 txns in 10m (or high 1h spend >= 4 txns).
    df["rule_r2_velocity_burst"] = ((df["txn_count_10m"] >= 3) | (df["txn_count_1h"] >= 4)).astype(int)

    # ------------------------------------------------------------------
    # Rule 3: Impossible Geo-Velocity (> 500 km in <= 60 mins)
    # ------------------------------------------------------------------
    df["rule_r3_geo_velocity"] = (
        df["mins_since_prev_txn"].notna()
        & (df["mins_since_prev_txn"] <= 60.0)
        & (df["dist_from_prev_km"] > 500.0)
    ).astype(int)

    # ------------------------------------------------------------------
    # Rule 4: Midnight High-Value Card-Not-Present at High-Risk MCC
    # ------------------------------------------------------------------
    df["rule_r4_midnight_cnp"] = (
        (df["is_late_night_window"] == 1)
        & (df["is_card_not_present"] == 1)
        & (df["is_high_risk_mcc"] == 1)
        & (df["amount"] >= 500.0)
    ).astype(int)

    # ------------------------------------------------------------------
    # Rule 5: Card Testing Sequence (<= $5 micro-probe & >= $300 cashout within 15m)
    # ------------------------------------------------------------------
    is_cashout_after_micro = (
        (df["amount"] >= 300.0)
        & (df["is_card_not_present"] == 1)
        & df["prev_amount"].notna()
        & (df["prev_amount"] <= 5.0)
        & df["mins_since_prev_txn"].notna()
        & (df["mins_since_prev_txn"] <= 15.0)
    )
    is_micro_before_cashout = (
        (df["amount"] <= 5.0)
        & (df["is_card_not_present"] == 1)
        & df["next_amount"].notna()
        & (df["next_amount"] >= 300.0)
        & (df["next_is_cnp"] == 1)
        & df["mins_to_next_txn"].notna()
        & (df["mins_to_next_txn"] <= 15.0)
    )
    df["rule_r5_card_testing"] = (is_cashout_after_micro | is_micro_before_cashout).astype(int)

    # Composite rule counts & weighted risk score (0-100)
    rule_cols = [
        "rule_r1_amount_outlier",
        "rule_r2_velocity_burst",
        "rule_r3_geo_velocity",
        "rule_r4_midnight_cnp",
        "rule_r5_card_testing",
    ]
    df["rules_triggered_count"] = df[rule_cols].sum(axis=1)
    df["is_flagged_any_rule"] = (df["rules_triggered_count"] >= 1).astype(int)
    df["is_flagged_multi_rule"] = (df["rules_triggered_count"] >= 2).astype(int)

    weighted_score = (
        df["rule_r1_amount_outlier"] * 25
        + df["rule_r2_velocity_burst"] * 40
        + df["rule_r3_geo_velocity"] * 45
        + df["rule_r4_midnight_cnp"] * 35
        + df["rule_r5_card_testing"] * 45
    )
    df["fraud_risk_score"] = np.clip(weighted_score, 0, 100)

    def _primary_reason(row: pd.Series) -> str:
        reasons = []
        if row["rule_r3_geo_velocity"]:
            reasons.append("R3_GEO_VELOCITY")
        if row["rule_r5_card_testing"]:
            reasons.append("R5_CARD_TESTING")
        if row["rule_r2_velocity_burst"]:
            reasons.append("R2_VELOCITY_BURST")
        if row["rule_r4_midnight_cnp"]:
            reasons.append("R4_MIDNIGHT_CNP")
        if row["rule_r1_amount_outlier"]:
            reasons.append("R1_AMOUNT_OUTLIER")
        return "|".join(reasons) if reasons else "NONE"

    df["triggered_rules_label"] = df.apply(_primary_reason, axis=1)
    df["flag_outcome"] = np.select(
        [
            (df["is_flagged_any_rule"] == 1) & (df["is_fraud"] == 1),
            (df["is_flagged_any_rule"] == 1) & (df["is_fraud"] == 0),
            (df["is_flagged_any_rule"] == 0) & (df["is_fraud"] == 1),
        ],
        ["TP", "FP", "FN"],
        default="TN",
    )
    return df


def evaluate_rule(y_true: np.ndarray, y_pred: np.ndarray, amounts: np.ndarray, rule_name: str, rule_code: str) -> dict[str, Any]:
    """Compute binary classification metrics for a fraud rule vs labelled fraud."""
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())

    flagged_count = tp + fp
    labelled_fraud = tp + fn
    precision = tp / flagged_count if flagged_count > 0 else 0.0
    recall = tp / labelled_fraud if labelled_fraud > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0

    prevented_loss = float(amounts[(y_pred == 1) & (y_true == 1)].sum())
    missed_loss = float(amounts[(y_pred == 0) & (y_true == 1)].sum())
    false_alarm_volume = float(amounts[(y_pred == 1) & (y_true == 0)].sum())

    return {
        "rule_code": rule_code,
        "rule_name": rule_name,
        "total_transactions": int(len(y_true)),
        "labelled_fraud_count": labelled_fraud,
        "flagged_count": flagged_count,
        "true_positives": tp,
        "false_positives": fp,
        "false_negatives": fn,
        "true_negatives": tn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "false_positive_rate": round(fpr, 6),
        "prevented_fraud_amount": round(prevented_loss, 2),
        "missed_fraud_amount": round(missed_loss, 2),
        "false_alarm_amount": round(false_alarm_volume, 2),
    }


def export_warehouse_csvs(
    df: pd.DataFrame,
    cardholders: pd.DataFrame,
    merchants: pd.DataFrame,
    eval_df: pd.DataFrame,
    root: Path,
) -> None:
    """Export normalized Star-Schema CSV files ready for Oracle SQL*Loader and Power BI."""
    wh_dir = root / "data" / "warehouse"
    wh_dir.mkdir(parents=True, exist_ok=True)

    # DIM_DATE
    dates = pd.to_datetime(df["txn_date"].unique())
    dim_date = pd.DataFrame({"full_date": sorted(dates)})
    dim_date["date_key"] = dim_date["full_date"].dt.strftime("%Y%m%d").astype(int)
    dim_date["date_iso"] = dim_date["full_date"].dt.strftime("%Y-%m-%d")
    dim_date["year_num"] = dim_date["full_date"].dt.year
    dim_date["quarter_num"] = dim_date["full_date"].dt.quarter
    dim_date["month_num"] = dim_date["full_date"].dt.month
    dim_date["month_name"] = dim_date["full_date"].dt.strftime("%b")
    dim_date["day_of_week"] = dim_date["full_date"].dt.dayofweek + 1
    dim_date["day_name"] = dim_date["full_date"].dt.strftime("%a")
    dim_date["is_weekend"] = dim_date["day_of_week"].isin([6, 7]).astype(int)
    dim_date = dim_date[
        ["date_key", "date_iso", "year_num", "quarter_num", "month_num", "month_name", "day_of_week", "day_name", "is_weekend"]
    ]
    dim_date.to_csv(wh_dir / "dim_date.csv", index=False)

    # DIM_CARDHOLDER & DIM_MERCHANT
    cardholders.to_csv(wh_dir / "dim_cardholder.csv", index=False)
    merchants.drop(columns=["cat_mean_amt", "cat_std_amt"]).to_csv(wh_dir / "dim_merchant.csv", index=False)

    # DIM_FRAUD_RULE
    dim_rules = pd.DataFrame(
        [
            {"rule_id": 1, "rule_code": "R1", "rule_name": "High-Amount Statistical Outlier (Z-Score/MAD)", "severity": "MEDIUM", "weight_score": 25},
            {"rule_id": 2, "rule_code": "R2", "rule_name": "Cross-Midnight Rapid Velocity Burst (10m/1h)", "severity": "HIGH", "weight_score": 40},
            {"rule_id": 3, "rule_code": "R3", "rule_name": "Impossible Geo-Velocity (>500 km in <=60m)", "severity": "CRITICAL", "weight_score": 45},
            {"rule_id": 4, "rule_code": "R4", "rule_name": "Midnight High-Value CNP at High-Risk MCC", "severity": "HIGH", "weight_score": 35},
            {"rule_id": 5, "rule_code": "R5", "rule_name": "Card Testing Micro-Probe & Cashout Pair", "severity": "CRITICAL", "weight_score": 45},
        ]
    )
    dim_rules.to_csv(wh_dir / "dim_fraud_rule.csv", index=False)

    # FACT_TRANSACTIONS
    fact_cols = [
        "transaction_id",
        "card_id",
        "merchant_id",
        "txn_date",
        "txn_ts",
        "txn_hour",
        "amount",
        "currency",
        "channel",
        "is_card_not_present",
        "txn_city",
        "txn_country",
        "txn_lat",
        "txn_lon",
        "is_midnight_edge_window",
        "was_midnight_24h_fixed",
        "txn_count_10m",
        "txn_count_1h",
        "amt_sum_1h",
        "dist_from_prev_km",
        "mins_since_prev_txn",
        "amount_zscore_card",
        "amount_mod_zscore_mcc",
        "rule_r1_amount_outlier",
        "rule_r2_velocity_burst",
        "rule_r3_geo_velocity",
        "rule_r4_midnight_cnp",
        "rule_r5_card_testing",
        "rules_triggered_count",
        "is_flagged_any_rule",
        "is_flagged_multi_rule",
        "fraud_risk_score",
        "triggered_rules_label",
        "is_fraud",
        "fraud_scenario",
        "flag_outcome",
    ]
    fact_df = df[fact_cols].copy()
    fact_df["date_key"] = fact_df["txn_date"].str.replace("-", "", regex=False).astype(int)
    fact_df["txn_ts"] = fact_df["txn_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
    fact_df.to_csv(wh_dir / "fact_transactions.csv", index=False)

    # FACT_FRAUD_FLAGS (bridge table for rule-level drill-down)
    flag_rows = []
    rule_map = [
        (1, "rule_r1_amount_outlier"),
        (2, "rule_r2_velocity_burst"),
        (3, "rule_r3_geo_velocity"),
        (4, "rule_r4_midnight_cnp"),
        (5, "rule_r5_card_testing"),
    ]
    for rid, col in rule_map:
        sub = df[df[col] == 1][["transaction_id", "date_key" if "date_key" in df.columns else "txn_date", "is_fraud", "fraud_risk_score"]].copy()
        sub["rule_id"] = rid
        if "txn_date" in sub.columns:
            sub["date_key"] = sub["txn_date"].str.replace("-", "", regex=False).astype(int)
            sub = sub.drop(columns=["txn_date"])
        flag_rows.append(sub)
    fact_flags = pd.concat(flag_rows, ignore_index=True)
    fact_flags.insert(0, "flag_id", range(1, len(fact_flags) + 1))
    fact_flags = fact_flags[["flag_id", "transaction_id", "rule_id", "date_key", "fraud_risk_score", "is_fraud"]]
    fact_flags.to_csv(wh_dir / "fact_fraud_flags.csv", index=False)

    eval_df.to_csv(wh_dir / "rule_evaluation_summary.csv", index=False)


def build_dashboard_json(df: pd.DataFrame, eval_df: pd.DataFrame, audit: dict[str, Any], out_path: Path) -> None:
    """Create pre-aggregated JSON payload consumed by the interactive HTML dashboard."""
    daily = (
        df.groupby("txn_date")
        .agg(
            total_txns=("transaction_id", "count"),
            flagged_txns=("is_flagged_any_rule", "sum"),
            fraud_txns=("is_fraud", "sum"),
            tp_txns=("flag_outcome", lambda s: int((s == "TP").sum())),
            total_amount=("amount", "sum"),
            flagged_amount=("amount", lambda s: float(s[df.loc[s.index, "is_flagged_any_rule"] == 1].sum())),
        )
        .reset_index()
        .sort_values("txn_date")
    )

    hourly = (
        df.groupby("txn_hour")
        .agg(
            total_txns=("transaction_id", "count"),
            flagged_txns=("is_flagged_any_rule", "sum"),
            fraud_txns=("is_fraud", "sum"),
        )
        .reset_index()
        .sort_values("txn_hour")
    )

    by_channel = (
        df.groupby("channel")
        .agg(
            total_txns=("transaction_id", "count"),
            flagged_txns=("is_flagged_any_rule", "sum"),
            fraud_txns=("is_fraud", "sum"),
            total_amount=("amount", "sum"),
        )
        .reset_index()
    )

    by_category = (
        df.groupby("merchant_category")
        .agg(
            total_txns=("transaction_id", "count"),
            flagged_txns=("is_flagged_any_rule", "sum"),
            fraud_txns=("is_fraud", "sum"),
            total_amount=("amount", "sum"),
        )
        .reset_index()
        .sort_values("fraud_txns", ascending=False)
    )

    by_tier = (
        df.groupby("card_tier")
        .agg(
            total_txns=("transaction_id", "count"),
            flagged_txns=("is_flagged_any_rule", "sum"),
            fraud_txns=("is_fraud", "sum"),
        )
        .reset_index()
    )

    # All flagged + missed fraud rows (compact slice for rich client-side interactive slicer/drilldown)
    interesting = df[(df["is_flagged_any_rule"] == 1) | (df["is_fraud"] == 1)].copy()
    interesting["txn_ts_str"] = interesting["txn_ts"].dt.strftime("%Y-%m-%d %H:%M:%S")
    sample_cols = [
        "transaction_id",
        "card_id",
        "card_tier",
        "merchant_id",
        "merchant_category",
        "txn_date",
        "txn_ts_str",
        "txn_hour",
        "amount",
        "channel",
        "txn_city",
        "txn_country",
        "is_midnight_edge_window",
        "txn_count_10m",
        "dist_from_prev_km",
        "amount_zscore_card",
        "rules_triggered_count",
        "fraud_risk_score",
        "triggered_rules_label",
        "is_flagged_any_rule",
        "is_fraud",
        "fraud_scenario",
        "flag_outcome",
    ]
    flagged_records = interesting[sample_cols].sort_values(
        ["fraud_risk_score", "amount"], ascending=[False, False]
    ).to_dict(orient="records")

    payload = {
        "audit": audit,
        "rule_evaluation": eval_df.to_dict(orient="records"),
        "daily": daily.to_dict(orient="records"),
        "hourly": hourly.to_dict(orient="records"),
        "by_channel": by_channel.to_dict(orient="records"),
        "by_category": by_category.to_dict(orient="records"),
        "by_tier": by_tier.to_dict(orient="records"),
        "flagged_and_fraud_rows": flagged_records,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def build_fallback_dimensions(
    df_raw: pd.DataFrame,
    cardholders_path: Path | None,
    merchants_path: Path | None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load dimension CSVs if present, synthesizing missing IDs for standalone custom CSV uploads."""
    if cardholders_path and cardholders_path.exists():
        cardholders = pd.read_csv(cardholders_path)
    else:
        cardholders = pd.DataFrame(columns=[
            "card_id", "customer_id", "card_tier", "credit_limit",
            "home_city", "home_country", "home_lat", "home_lon", "account_age_months",
        ])

    existing_cards = set(cardholders["card_id"].astype(str))
    missing_cards = [c for c in df_raw["card_id"].astype(str).unique() if c not in existing_cards]
    if missing_cards:
        extra_cards = pd.DataFrame({
            "card_id": missing_cards,
            "customer_id": [f"CUST_{c}" for c in missing_cards],
            "card_tier": df_raw.groupby("card_id")["card_tier"].first().reindex(missing_cards).fillna("CLASSIC").values
            if "card_tier" in df_raw.columns else "CLASSIC",
            "credit_limit": 10000.0,
            "home_city": df_raw.groupby("card_id")["txn_city"].first().reindex(missing_cards).fillna("Unknown").values
            if "txn_city" in df_raw.columns else "Unknown",
            "home_country": df_raw.groupby("card_id")["txn_country"].first().reindex(missing_cards).fillna("US").values
            if "txn_country" in df_raw.columns else "US",
            "home_lat": 40.7128,
            "home_lon": -74.0060,
            "account_age_months": 24,
        })
        cardholders = extra_cards if cardholders.empty else pd.concat([cardholders, extra_cards], ignore_index=True)

    if merchants_path and merchants_path.exists():
        merchants = pd.read_csv(merchants_path)
    else:
        merchants = pd.DataFrame(columns=[
            "merchant_id", "merchant_name", "mcc_code", "merchant_category",
            "merchant_city", "merchant_country", "merchant_lat", "merchant_lon",
            "is_high_risk_mcc", "cat_mean_amt", "cat_std_amt",
        ])

    existing_merch = set(merchants["merchant_id"].astype(str))
    missing_merch = [m for m in df_raw["merchant_id"].astype(str).unique() if m not in existing_merch]
    if missing_merch:
        high_risk_cats = {
            "Online Gaming & Betting", "Jewelry & Luxury Goods", "Electronics & Appliances",
            "Airlines & Travel", "Crypto & Wire Transfers",
        }
        cats = (
            df_raw.groupby("merchant_id")["merchant_category"].first().reindex(missing_merch).fillna("General Retail").values
            if "merchant_category" in df_raw.columns else ["General Retail"] * len(missing_merch)
        )
        extra_merch = pd.DataFrame({
            "merchant_id": missing_merch,
            "merchant_name": [f"Merchant {m}" for m in missing_merch],
            "mcc_code": "5999",
            "merchant_category": cats,
            "merchant_city": "Online",
            "merchant_country": "US",
            "merchant_lat": 40.7128,
            "merchant_lon": -74.0060,
            "is_high_risk_mcc": [1 if c in high_risk_cats else 0 for c in cats],
            "cat_mean_amt": float(pd.to_numeric(df_raw["amount"], errors="coerce").median() or 120.0),
            "cat_std_amt": float(pd.to_numeric(df_raw["amount"], errors="coerce").std() or 80.0),
        })
        merchants = extra_merch if merchants.empty else pd.concat([merchants, extra_merch], ignore_index=True)

    return cardholders, merchants


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean credit card transactions and score R1-R5 fraud rules.")
    parser.add_argument("--input", type=Path, default=None, help="Optional path to a custom raw transactions CSV file.")
    parser.add_argument("--cardholders", type=Path, default=None, help="Optional path to cardholders CSV.")
    parser.add_argument("--merchants", type=Path, default=None, help="Optional path to merchants CSV.")
    parser.add_argument("--rebuild-dashboard", action="store_true", help="Also rebuild HTML dashboard and PDF report.")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "data" / "raw"
    proc_dir = root / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    input_csv = args.input if args.input else (raw_dir / "transactions_raw.csv")
    ch_csv = args.cardholders if args.cardholders else (raw_dir / "cardholders.csv")
    mc_csv = args.merchants if args.merchants else (raw_dir / "merchants.csv")

    df_raw = pd.read_csv(input_csv)
    cardholders, merchants = build_fallback_dimensions(df_raw, ch_csv, mc_csv)

    df_clean, audit = clean_transactions(df_raw, cardholders, merchants)
    df_scored = apply_fraud_rules_and_outliers(df_clean)

    # Evaluate all 5 rules + composite policies
    y_true = df_scored["is_fraud"].to_numpy()
    amounts = df_scored["amount"].to_numpy()
    eval_rows = [
        evaluate_rule(y_true, df_scored["rule_r1_amount_outlier"].to_numpy(), amounts, "High-Amount Statistical Outlier (Z-Score/MAD)", "R1"),
        evaluate_rule(y_true, df_scored["rule_r2_velocity_burst"].to_numpy(), amounts, "Cross-Midnight Rapid Velocity Burst (10m/1h)", "R2"),
        evaluate_rule(y_true, df_scored["rule_r3_geo_velocity"].to_numpy(), amounts, "Impossible Geo-Velocity (>500 km in <=60m)", "R3"),
        evaluate_rule(y_true, df_scored["rule_r4_midnight_cnp"].to_numpy(), amounts, "Midnight High-Value CNP at High-Risk MCC", "R4"),
        evaluate_rule(y_true, df_scored["rule_r5_card_testing"].to_numpy(), amounts, "Card Testing Micro-Probe & Cashout Pair", "R5"),
        evaluate_rule(y_true, df_scored["is_flagged_any_rule"].to_numpy(), amounts, "Combined Policy (>= 1 Rule Triggered)", "ANY_RULE"),
        evaluate_rule(y_true, df_scored["is_flagged_multi_rule"].to_numpy(), amounts, "High-Confidence Policy (>= 2 Rules Triggered)", "MULTI_RULE"),
    ]
    eval_df = pd.DataFrame(eval_rows)

    # Save processed outputs
    df_scored.to_csv(proc_dir / "transactions_clean.csv", index=False)
    eval_df.to_csv(proc_dir / "fraud_rule_evaluation.csv", index=False)
    (proc_dir / "data_quality_metrics.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")

    export_warehouse_csvs(df_scored, cardholders, merchants, eval_df, root)
    build_dashboard_json(df_scored, eval_df, audit, proc_dir / "dashboard_summary.json")

    if args.rebuild_dashboard:
        import build_html_dashboard
        import build_pdf_report
        build_html_dashboard.main()
        build_pdf_report.main()

    print("=== DATA QUALITY AUDIT ===")
    for k, v in audit.items():
        print(f"  {k}: {v}")
    print("\n=== FRAUD RULE EVALUATION (FLAGGED VS LABELLED) ===")
    print(eval_df[["rule_code", "flagged_count", "labelled_fraud_count", "true_positives", "false_positives", "precision", "recall", "f1_score"]].to_string(index=False))


if __name__ == "__main__":
    main()
