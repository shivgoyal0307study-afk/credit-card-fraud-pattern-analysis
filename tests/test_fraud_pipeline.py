"""
Unit and Integration Tests for Credit Card Fraud Cleaning, Outlier & Rule Engine.
Covers:
  - Midnight '24:00:00' timestamp normalization
  - Exact & near-duplicate removal without harming cross-merchant velocity bursts
  - Cross-midnight sliding velocity detection (Rule R2)
  - Geo-velocity detection (Rule R3)
  - Midnight high-value CNP detection (Rule R4)
  - Card testing sequence detection (Rule R5)
  - Statistical outlier detection (Rule R1)
  - Reconciled Precision & Recall on generated warehouse dataset
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))

from fraud_cleaning_and_rules import (  # noqa: E402
    apply_fraud_rules_and_outliers,
    build_fallback_dimensions,
    clean_transactions,
    evaluate_rule,
    parse_midnight_safe_timestamps,
)


class TestFraudPipeline(unittest.TestCase):
    def test_midnight_24h_timestamp_parsing(self) -> None:
        s = pd.Series(["2026-01-15 24:00:00", "2026-01-31 24:00:00", "2026-02-01 00:05:12"])
        parsed, fixed_mask = parse_midnight_safe_timestamps(s)
        self.assertEqual(list(fixed_mask), [True, True, False])
        self.assertEqual(parsed.iloc[0], pd.Timestamp("2026-01-16 00:00:00"))
        self.assertEqual(parsed.iloc[1], pd.Timestamp("2026-02-01 00:00:00"))
        self.assertEqual(parsed.iloc[2], pd.Timestamp("2026-02-01 00:05:12"))

    def test_dedup_keeps_cross_midnight_burst_and_drops_double_tap(self) -> None:
        cardholders = pd.DataFrame(
            [{"card_id": "C1", "customer_id": "CU1", "card_tier": "GOLD", "credit_limit": 8000, "home_city": "New York", "home_country": "US"}]
        )
        merchants = pd.DataFrame(
            [
                {"merchant_id": "M1", "merchant_name": "Merch1", "mcc_code": "5732", "merchant_category": "Electronics & Appliances", "is_high_risk_mcc": 1, "cat_mean_amt": 300.0, "cat_std_amt": 200.0},
                {"merchant_id": "M2", "merchant_name": "Merch2", "mcc_code": "5732", "merchant_category": "Electronics & Appliances", "is_high_risk_mcc": 1, "cat_mean_amt": 300.0, "cat_std_amt": 200.0},
                {"merchant_id": "M3", "merchant_name": "Merch3", "mcc_code": "5732", "merchant_category": "Electronics & Appliances", "is_high_risk_mcc": 1, "cat_mean_amt": 300.0, "cat_std_amt": 200.0},
            ]
        )
        raw = pd.DataFrame(
            [
                # Exact duplicate ID
                {"transaction_id": "T1", "card_id": "C1", "merchant_id": "M1", "txn_timestamp": "2026-01-10 23:56:00", "amount": 250.0, "currency": "USD", "channel": "online ", "is_card_not_present": 1, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.71, "txn_lon": -74.00, "is_fraud": 1, "fraud_scenario": "CROSS_MIDNIGHT_VELOCITY"},
                {"transaction_id": "T1", "card_id": "C1", "merchant_id": "M1", "txn_timestamp": "2026-01-10 23:56:00", "amount": 250.0, "currency": "USD", "channel": "ONLINE", "is_card_not_present": 1, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.71, "txn_lon": -74.00, "is_fraud": 1, "fraud_scenario": "CROSS_MIDNIGHT_VELOCITY"},
                # Near-duplicate double-tap (same card, merchant, amount within 8 sec)
                {"transaction_id": "T1_DUP", "card_id": "C1", "merchant_id": "M1", "txn_timestamp": "2026-01-10 23:56:08", "amount": 250.0, "currency": "USD", "channel": "ONLINE", "is_card_not_present": 1, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.71, "txn_lon": -74.00, "is_fraud": 0, "fraud_scenario": "LEGITIMATE"},
                # Cross-midnight burst legs (different merchants/amounts)
                {"transaction_id": "T2", "card_id": "C1", "merchant_id": "M2", "txn_timestamp": "2026-01-10 23:58:30", "amount": 280.0, "currency": "USD", "channel": "ONLINE", "is_card_not_present": 1, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.71, "txn_lon": -74.00, "is_fraud": 1, "fraud_scenario": "CROSS_MIDNIGHT_VELOCITY"},
                {"transaction_id": "T3", "card_id": "C1", "merchant_id": "M3", "txn_timestamp": "2026-01-11 00:01:15", "amount": 310.0, "currency": "USD", "channel": "ONLINE", "is_card_not_present": 1, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.71, "txn_lon": -74.00, "is_fraud": 1, "fraud_scenario": "CROSS_MIDNIGHT_VELOCITY"},
                # Corrupt negative amount
                {"transaction_id": "T_NEG", "card_id": "C1", "merchant_id": "M1", "txn_timestamp": "2026-01-11 10:00:00", "amount": -15.0, "currency": "USD", "channel": "POS_CHIP", "is_card_not_present": 0, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.71, "txn_lon": -74.00, "is_fraud": 0, "fraud_scenario": "LEGITIMATE"},
            ]
        )

        clean, audit = clean_transactions(raw, cardholders, merchants)
        self.assertEqual(audit["exact_duplicate_ids_removed"], 1)
        self.assertEqual(audit["near_duplicate_double_taps_removed"], 1)
        self.assertEqual(audit["non_positive_amounts_dropped"], 1)
        self.assertEqual(len(clean), 3)

        scored = apply_fraud_rules_and_outliers(clean)
        t3_row = scored.loc[scored["transaction_id"] == "T3"].iloc[0]
        self.assertEqual(t3_row["txn_count_10m"], 3)
        self.assertEqual(t3_row["rule_r2_velocity_burst"], 1)
        self.assertEqual(t3_row["is_midnight_edge_window"], 1)

    def test_geo_velocity_and_card_testing_rules(self) -> None:
        cardholders = pd.DataFrame(
            [{"card_id": "C2", "customer_id": "CU2", "card_tier": "CLASSIC", "credit_limit": 3000, "home_city": "New York", "home_country": "US"}]
        )
        merchants = pd.DataFrame(
            [
                {"merchant_id": "M_NY", "merchant_name": "NY Store", "mcc_code": "5411", "merchant_category": "Grocery & Supermarkets", "is_high_risk_mcc": 0, "cat_mean_amt": 45.0, "cat_std_amt": 25.0},
                {"merchant_id": "M_LON", "merchant_name": "London Lux", "mcc_code": "5944", "merchant_category": "Jewelry & Luxury Goods", "is_high_risk_mcc": 1, "cat_mean_amt": 500.0, "cat_std_amt": 300.0},
            ]
        )
        raw = pd.DataFrame(
            [
                {"transaction_id": "A1", "card_id": "C2", "merchant_id": "M_NY", "txn_timestamp": "2026-01-12 12:00:00", "amount": 2.00, "currency": "USD", "channel": "ONLINE", "is_card_not_present": 1, "txn_city": "New York", "txn_country": "US", "txn_lat": 40.7128, "txn_lon": -74.0060, "is_fraud": 1, "fraud_scenario": "CARD_TESTING_MICRO"},
                {"transaction_id": "A2", "card_id": "C2", "merchant_id": "M_LON", "txn_timestamp": "2026-01-12 12:10:00", "amount": 850.00, "currency": "USD", "channel": "ONLINE", "is_card_not_present": 1, "txn_city": "London", "txn_country": "UK", "txn_lat": 51.5074, "txn_lon": -0.1278, "is_fraud": 1, "fraud_scenario": "CARD_TESTING_CASHOUT"},
            ]
        )
        clean, _ = clean_transactions(raw, cardholders, merchants)
        scored = apply_fraud_rules_and_outliers(clean)
        self.assertEqual(scored.loc[scored["transaction_id"] == "A1", "rule_r5_card_testing"].iloc[0], 1)
        self.assertEqual(scored.loc[scored["transaction_id"] == "A2", "rule_r5_card_testing"].iloc[0], 1)
        self.assertEqual(scored.loc[scored["transaction_id"] == "A2", "rule_r3_geo_velocity"].iloc[0], 1)
        self.assertGreater(scored.loc[scored["transaction_id"] == "A2", "dist_from_prev_km"].iloc[0], 5000.0)

    def test_processed_outputs_integrity(self) -> None:
        proc_dir = ROOT / "data" / "processed"
        audit = json.loads((proc_dir / "data_quality_metrics.json").read_text(encoding="utf-8"))
        eval_df = pd.read_csv(proc_dir / "fraud_rule_evaluation.csv")
        clean_df = pd.read_csv(proc_dir / "transactions_clean.csv")

        self.assertEqual(len(clean_df), audit["clean_row_count"])
        self.assertEqual(int(clean_df["is_fraud"].sum()), audit["clean_fraud_count"])
        self.assertGreaterEqual(len(eval_df), 7)

        any_row = eval_df.loc[eval_df["rule_code"] == "ANY_RULE"].iloc[0]
        self.assertEqual(any_row["true_positives"] + any_row["false_negatives"], audit["clean_fraud_count"])
        self.assertGreater(any_row["recall"], 0.90)

        recomputed = evaluate_rule(
            clean_df["is_fraud"].to_numpy(),
            clean_df["is_flagged_any_rule"].to_numpy(),
            clean_df["amount"].to_numpy(),
            "Check",
            "ANY_RULE",
        )
        self.assertEqual(recomputed["precision"], any_row["precision"])
        self.assertEqual(recomputed["recall"], any_row["recall"])

    def test_custom_standalone_csv_dimension_fallback(self) -> None:
        raw = pd.DataFrame(
            [
                {
                    "transaction_id": "CUST_1",
                    "card_id": "NEW_CARD_99",
                    "merchant_id": "NEW_MERCH_88",
                    "merchant_category": "Crypto & Wire Transfers",
                    "txn_timestamp": "2026-04-01 23:59:00",
                    "amount": 2.00,
                    "channel": "ONLINE",
                    "txn_lat": 40.7128,
                    "txn_lon": -74.0060,
                    "is_fraud": 1,
                },
                {
                    "transaction_id": "CUST_2",
                    "card_id": "NEW_CARD_99",
                    "merchant_id": "NEW_MERCH_89",
                    "merchant_category": "Crypto & Wire Transfers",
                    "txn_timestamp": "2026-04-02 00:05:00",
                    "amount": 1200.00,
                    "channel": "ONLINE",
                    "txn_lat": 51.5074,
                    "txn_lon": -0.1278,
                    "is_fraud": 1,
                },
            ]
        )
        cards, merchs = build_fallback_dimensions(raw, None, None)
        clean, audit = clean_transactions(raw, cards, merchs)
        scored = apply_fraud_rules_and_outliers(clean)
        self.assertEqual(audit["clean_row_count"], 2)
        self.assertEqual(int(scored.loc[scored["transaction_id"] == "CUST_2", "rule_r4_midnight_cnp"].iloc[0]), 1)
        self.assertEqual(int(scored.loc[scored["transaction_id"] == "CUST_2", "rule_r5_card_testing"].iloc[0]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
