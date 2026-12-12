"""
Synthetic Credit Card Transaction Dataset Generator
===================================================
Generates a realistic banking dataset (~50,000 base transactions + injected
data-quality anomalies) for Credit Card Transaction and Fraud Pattern Analysis.

Injected real-world challenges:
1. Imbalanced classes (~1.6% labelled fraud).
2. Duplicate transactions (exact row duplicates + near-duplicate double-taps).
3. Midnight time edge cases (cross-midnight velocity bursts 23:55-00:10,
   malformed '24:00:00' timestamps, and late-night CNP spikes).
4. Missing values, negative/zero anomalous amounts, and casing noise.
"""

from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime, timedelta
import numpy as np
import pandas as pd


RANDOM_SEED = 42
BASE_TXN_COUNT = 50_000
NUM_CARDHOLDERS = 2_000
NUM_MERCHANTS = 250


CITIES = [
    ("New York", "US", 40.7128, -74.0060),
    ("Chicago", "US", 41.8781, -87.6298),
    ("San Francisco", "US", 37.7749, -122.4194),
    ("Miami", "US", 25.7617, -80.1918),
    ("Dallas", "US", 32.7767, -96.7970),
    ("London", "UK", 51.5074, -0.1278),
    ("Toronto", "CA", 43.6532, -79.3832),
    ("Frankfurt", "DE", 50.1109, 8.6821),
    ("Singapore", "SG", 1.3521, 103.8198),
    ("Lagos", "NG", 6.5244, 3.3792),
]

MCC_CATEGORIES = [
    ("5411", "Grocery & Supermarkets", 45.0, 28.0, 0),
    ("5812", "Restaurants & Dining", 55.0, 35.0, 0),
    ("5541", "Fuel & Service Stations", 48.0, 20.0, 0),
    ("5912", "Pharmacy & Health", 38.0, 24.0, 0),
    ("5311", "Department Stores", 110.0, 75.0, 0),
    ("4511", "Airlines & Travel", 420.0, 260.0, 1),
    ("5732", "Electronics & Appliances", 360.0, 250.0, 1),
    ("5944", "Jewelry & Luxury Goods", 580.0, 390.0, 1),
    ("6051", "Crypto & Wire Transfers", 480.0, 340.0, 1),
    ("7995", "Online Gaming & Betting", 190.0, 140.0, 1),
]


def generate_cardholders(rng: np.random.Generator) -> pd.DataFrame:
    """Create dimension table for cardholders."""
    tiers = rng.choice(["CLASSIC", "GOLD", "PLATINUM", "INFINITE"], size=NUM_CARDHOLDERS, p=[0.45, 0.30, 0.18, 0.07])
    tier_limits = {"CLASSIC": 3000, "GOLD": 8000, "PLATINUM": 20000, "INFINITE": 50000}
    home_city_idx = rng.choice(5, size=NUM_CARDHOLDERS, p=[0.30, 0.20, 0.20, 0.15, 0.15])

    rows = []
    for i in range(NUM_CARDHOLDERS):
        city, country, lat, lon = CITIES[home_city_idx[i]]
        tier = str(tiers[i])
        base_limit = tier_limits[tier]
        credit_limit = int(base_limit * rng.uniform(0.85, 1.25))
        rows.append(
            {
                "card_id": f"CARD_{100001 + i}",
                "customer_id": f"CUST_{20001 + i}",
                "card_tier": tier,
                "credit_limit": credit_limit,
                "home_city": city,
                "home_country": country,
                "home_lat": round(lat + rng.normal(0, 0.05), 4),
                "home_lon": round(lon + rng.normal(0, 0.05), 4),
                "account_age_months": int(rng.integers(3, 120)),
            }
        )
    return pd.DataFrame(rows)


def generate_merchants(rng: np.random.Generator) -> pd.DataFrame:
    """Create dimension table for merchants."""
    rows = []
    for i in range(NUM_MERCHANTS):
        mcc, cat_name, mean_amt, std_amt, is_high_risk = MCC_CATEGORIES[i % len(MCC_CATEGORIES)]
        if i < 190:
            city_idx = int(rng.choice(5))
        else:
            city_idx = int(rng.integers(5, len(CITIES)))
        city, country, lat, lon = CITIES[city_idx]
        rows.append(
            {
                "merchant_id": f"MERCH_{5001 + i}",
                "merchant_name": f"{cat_name.split()[0]}_Merchant_{i + 1:03d}",
                "mcc_code": mcc,
                "merchant_category": cat_name,
                "merchant_city": city,
                "merchant_country": country,
                "merchant_lat": round(lat + rng.normal(0, 0.04), 4),
                "merchant_lon": round(lon + rng.normal(0, 0.04), 4),
                "is_high_risk_mcc": is_high_risk,
                "cat_mean_amt": mean_amt,
                "cat_std_amt": std_amt,
            }
        )
    return pd.DataFrame(rows)


def generate_transactions(
    rng: np.random.Generator,
    cardholders: pd.DataFrame,
    merchants: pd.DataFrame,
) -> pd.DataFrame:
    """Generate 50,000 legitimate + fraudulent transactions with realistic patterns."""
    start_dt = datetime(2026, 1, 1, 0, 0, 0)
    total_days = 90

    domestic_merchants = merchants[merchants["merchant_country"] == "US"].reset_index(drop=True)
    foreign_merchants = merchants[merchants["merchant_country"] != "US"].reset_index(drop=True)
    high_risk_merchants = merchants[merchants["is_high_risk_mcc"] == 1].reset_index(drop=True)

    n_legit = 49_200
    records = []

    # 1. Legitimate transactions (~98.4%)
    card_indices = rng.integers(0, len(cardholders), size=n_legit)
    merch_indices = rng.integers(0, len(domestic_merchants), size=n_legit)
    day_offsets = rng.integers(0, total_days, size=n_legit)
    # Peak daytime hours 08:00 - 22:00, fewer at night
    hour_probs = np.array([
        0.010, 0.006, 0.005, 0.005, 0.006, 0.010,
        0.020, 0.038, 0.055, 0.065, 0.070, 0.075,
        0.080, 0.075, 0.072, 0.070, 0.072, 0.075,
        0.070, 0.058, 0.045, 0.032, 0.025, 0.015,
    ])
    hour_probs = hour_probs / hour_probs.sum()
    hours = rng.choice(24, size=n_legit, p=hour_probs)
    minutes = rng.integers(0, 60, size=n_legit)
    seconds = rng.integers(0, 60, size=n_legit)

    channels = rng.choice(["POS_CHIP", "ONLINE", "CONTACTLESS", "MOBILE_WALLET"], size=n_legit, p=[0.42, 0.28, 0.20, 0.10])

    for i in range(n_legit):
        ch = cardholders.iloc[card_indices[i]]
        # 4% legitimate foreign travel spend
        if rng.random() < 0.04:
            m = foreign_merchants.iloc[int(rng.integers(0, len(foreign_merchants)))]
        else:
            m = domestic_merchants.iloc[merch_indices[i]]

        ts = start_dt + timedelta(
            days=int(day_offsets[i]),
            hours=int(hours[i]),
            minutes=int(minutes[i]),
            seconds=int(seconds[i]),
        )
        # Log-normal amount centered around category mean
        amt = float(max(1.50, rng.lognormal(mean=np.log(m["cat_mean_amt"]), sigma=0.55)))
        # Small portion (~0.5%) of legitimate high-value purchases to introduce realistic false-positive challenge
        if rng.random() < 0.005:
            amt *= rng.uniform(4.0, 7.0)
        amt = round(min(amt, ch["credit_limit"] * 0.85), 2)

        ch_label = str(channels[i])
        is_cnp = 1 if ch_label == "ONLINE" else 0
        records.append(
            {
                "transaction_id": f"TXN_{1000001 + i}",
                "card_id": ch["card_id"],
                "merchant_id": m["merchant_id"],
                "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": amt,
                "currency": "USD",
                "channel": ch_label,
                "is_card_not_present": is_cnp,
                "txn_city": m["merchant_city"],
                "txn_country": m["merchant_country"],
                "txn_lat": m["merchant_lat"],
                "txn_lon": m["merchant_lon"],
                "is_fraud": 0,
                "fraud_scenario": "LEGITIMATE",
            }
        )

    txn_seq = 1000001 + n_legit

    # 2. Fraud Scenarios (~800 fraud transactions -> ~1.6% overall)
    # Scenario A: Cross-midnight velocity bursts (45 bursts x 4 txns = 180 txns)
    for b in range(45):
        ch = cardholders.iloc[int(rng.integers(0, len(cardholders)))]
        base_day = int(rng.integers(1, total_days - 2))
        # Start at 23:54-23:58 so burst crosses midnight into 00:01-00:08
        burst_start = start_dt + timedelta(
            days=base_day,
            hours=23,
            minutes=int(rng.integers(54, 59)),
            seconds=int(rng.integers(0, 60)),
        )
        for k in range(4):
            m = high_risk_merchants.iloc[int(rng.integers(0, len(high_risk_merchants)))]
            ts = burst_start + timedelta(minutes=int(k * 2 + rng.integers(1, 3)), seconds=int(rng.integers(5, 50)))
            amt = round(float(rng.uniform(220, 950)), 2)
            records.append(
                {
                    "transaction_id": f"TXN_{txn_seq}",
                    "card_id": ch["card_id"],
                    "merchant_id": m["merchant_id"],
                    "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                    "amount": amt,
                    "currency": "USD",
                    "channel": "ONLINE",
                    "is_card_not_present": 1,
                    "txn_city": m["merchant_city"],
                    "txn_country": m["merchant_country"],
                    "txn_lat": m["merchant_lat"],
                    "txn_lon": m["merchant_lon"],
                    "is_fraud": 1,
                    "fraud_scenario": "CROSS_MIDNIGHT_VELOCITY",
                }
            )
            txn_seq += 1

    # Scenario B: Impossible Geo-Velocity Travel (95 pairs = 190 txns: 1 domestic anchor + 1 distant foreign fraud within 15-45 mins)
    for g in range(95):
        ch = cardholders.iloc[int(rng.integers(0, len(cardholders)))]
        base_ts = start_dt + timedelta(
            days=int(rng.integers(1, total_days - 2)),
            hours=int(rng.integers(8, 22)),
            minutes=int(rng.integers(0, 60)),
            seconds=int(rng.integers(0, 60)),
        )
        # Anchor legit-looking domestic txn in home city
        home_merch_pool = domestic_merchants[domestic_merchants["merchant_city"] == ch["home_city"]]
        m_home = home_merch_pool.iloc[int(rng.integers(0, len(home_merch_pool)))] if len(home_merch_pool) > 0 else domestic_merchants.iloc[0]
        records.append(
            {
                "transaction_id": f"TXN_{txn_seq}",
                "card_id": ch["card_id"],
                "merchant_id": m_home["merchant_id"],
                "txn_timestamp": base_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": round(float(rng.uniform(15, 85)), 2),
                "currency": "USD",
                "channel": "POS_CHIP",
                "is_card_not_present": 0,
                "txn_city": m_home["merchant_city"],
                "txn_country": m_home["merchant_country"],
                "txn_lat": m_home["merchant_lat"],
                "txn_lon": m_home["merchant_lon"],
                "is_fraud": 0,
                "fraud_scenario": "LEGITIMATE",
            }
        )
        txn_seq += 1

        # Distant foreign fraud 12-40 minutes later
        m_far = foreign_merchants.iloc[int(rng.integers(0, len(foreign_merchants)))]
        far_ts = base_ts + timedelta(minutes=int(rng.integers(12, 41)), seconds=int(rng.integers(0, 59)))
        records.append(
            {
                "transaction_id": f"TXN_{txn_seq}",
                "card_id": ch["card_id"],
                "merchant_id": m_far["merchant_id"],
                "txn_timestamp": far_ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": round(float(rng.uniform(350, 2400)), 2),
                "currency": "USD",
                "channel": "POS_CHIP",
                "is_card_not_present": 0,
                "txn_city": m_far["merchant_city"],
                "txn_country": m_far["merchant_country"],
                "txn_lat": m_far["merchant_lat"],
                "txn_lon": m_far["merchant_lon"],
                "is_fraud": 1,
                "fraud_scenario": "GEO_IMPOSSIBLE_TRAVEL",
            }
        )
        txn_seq += 1

    # Scenario C: Midnight High-Value Card-Not-Present (175 txns between 00:00 - 04:15)
    for _ in range(175):
        ch = cardholders.iloc[int(rng.integers(0, len(cardholders)))]
        m = high_risk_merchants.iloc[int(rng.integers(0, len(high_risk_merchants)))]
        ts = start_dt + timedelta(
            days=int(rng.integers(1, total_days - 1)),
            hours=int(rng.integers(0, 4)),
            minutes=int(rng.integers(0, 60)),
            seconds=int(rng.integers(0, 60)),
        )
        amt = round(float(rng.uniform(620, 3200)), 2)
        records.append(
            {
                "transaction_id": f"TXN_{txn_seq}",
                "card_id": ch["card_id"],
                "merchant_id": m["merchant_id"],
                "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": amt,
                "currency": "USD",
                "channel": "ONLINE",
                "is_card_not_present": 1,
                "txn_city": m["merchant_city"],
                "txn_country": m["merchant_country"],
                "txn_lat": m["merchant_lat"],
                "txn_lon": m["merchant_lon"],
                "is_fraud": 1,
                "fraud_scenario": "MIDNIGHT_HIGH_VALUE_CNP",
            }
        )
        txn_seq += 1

    # Scenario D: Card Testing ($1-$4 micro-charge followed by $400-$1,800 spend within 3-12 min) -> 105 pairs (210 fraud txns)
    for _ in range(105):
        ch = cardholders.iloc[int(rng.integers(0, len(cardholders)))]
        m_test = high_risk_merchants.iloc[int(rng.integers(0, len(high_risk_merchants)))]
        m_big = high_risk_merchants.iloc[int(rng.integers(0, len(high_risk_merchants)))]
        ts1 = start_dt + timedelta(
            days=int(rng.integers(1, total_days - 2)),
            hours=int(rng.integers(0, 24)),
            minutes=int(rng.integers(0, 60)),
            seconds=int(rng.integers(0, 60)),
        )
        ts2 = ts1 + timedelta(minutes=int(rng.integers(3, 13)), seconds=int(rng.integers(0, 60)))

        records.append(
            {
                "transaction_id": f"TXN_{txn_seq}",
                "card_id": ch["card_id"],
                "merchant_id": m_test["merchant_id"],
                "txn_timestamp": ts1.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": round(float(rng.uniform(1.00, 4.50)), 2),
                "currency": "USD",
                "channel": "ONLINE",
                "is_card_not_present": 1,
                "txn_city": m_test["merchant_city"],
                "txn_country": m_test["merchant_country"],
                "txn_lat": m_test["merchant_lat"],
                "txn_lon": m_test["merchant_lon"],
                "is_fraud": 1,
                "fraud_scenario": "CARD_TESTING_MICRO",
            }
        )
        txn_seq += 1
        records.append(
            {
                "transaction_id": f"TXN_{txn_seq}",
                "card_id": ch["card_id"],
                "merchant_id": m_big["merchant_id"],
                "txn_timestamp": ts2.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": round(float(rng.uniform(420, 1850)), 2),
                "currency": "USD",
                "channel": "ONLINE",
                "is_card_not_present": 1,
                "txn_city": m_big["merchant_city"],
                "txn_country": m_big["merchant_country"],
                "txn_lat": m_big["merchant_lat"],
                "txn_lon": m_big["merchant_lon"],
                "is_fraud": 1,
                "fraud_scenario": "CARD_TESTING_CASHOUT",
            }
        )
        txn_seq += 1

    # Scenario E: Daytime Extreme Amount Outliers (140 txns)
    for _ in range(140):
        ch = cardholders.iloc[int(rng.integers(0, len(cardholders)))]
        m = high_risk_merchants.iloc[int(rng.integers(0, len(high_risk_merchants)))]
        ts = start_dt + timedelta(
            days=int(rng.integers(1, total_days - 1)),
            hours=int(rng.integers(7, 23)),
            minutes=int(rng.integers(0, 60)),
            seconds=int(rng.integers(0, 60)),
        )
        amt = round(float(min(ch["credit_limit"] * 0.95, rng.uniform(1400, 4800))), 2)
        records.append(
            {
                "transaction_id": f"TXN_{txn_seq}",
                "card_id": ch["card_id"],
                "merchant_id": m["merchant_id"],
                "txn_timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": amt,
                "currency": "USD",
                "channel": "ONLINE" if rng.random() < 0.7 else "POS_CHIP",
                "is_card_not_present": 1 if rng.random() < 0.7 else 0,
                "txn_city": m["merchant_city"],
                "txn_country": m["merchant_country"],
                "txn_lat": m["merchant_lat"],
                "txn_lon": m["merchant_lon"],
                "is_fraud": 1,
                "fraud_scenario": "EXTREME_OUTLIER",
            }
        )
        txn_seq += 1

    df = pd.DataFrame(records)
    return df


def inject_data_quality_issues(rng: np.random.Generator, df: pd.DataFrame) -> pd.DataFrame:
    """Inject realistic data-quality issues to be cleaned in Python/SQL."""
    df_dirty = df.copy()

    # 1. Exact duplicate rows (180 rows)
    exact_dups = df_dirty.sample(n=180, random_state=RANDOM_SEED)

    # 2. Near-duplicate double-tap rows (new transaction_id, same card+merchant+amount, +8 seconds) -> 120 rows
    near_dups = df_dirty[df_dirty["is_fraud"] == 0].sample(n=120, random_state=RANDOM_SEED + 1).copy()
    near_dups["transaction_id"] = [f"TXN_DUP_{i + 1:04d}" for i in range(len(near_dups))]
    near_dups["txn_timestamp"] = pd.to_datetime(near_dups["txn_timestamp"]) + pd.to_timedelta(
        rng.integers(3, 18, size=len(near_dups)), unit="s"
    )
    near_dups["txn_timestamp"] = near_dups["txn_timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")

    df_dirty = pd.concat([df_dirty, exact_dups, near_dups], ignore_index=True)

    # 3. Malformed '24:00:00' midnight edge-case timestamps (45 rows)
    midnight_idx = rng.choice(df_dirty.index, size=45, replace=False)
    for idx in midnight_idx:
        date_part = str(df_dirty.loc[idx, "txn_timestamp"])[:10]
        df_dirty.loc[idx, "txn_timestamp"] = f"{date_part} 24:00:00"

    # 4. Missing amounts (35 rows) & negative/zero erroneous amounts (25 rows)
    miss_idx = rng.choice(df_dirty[df_dirty["is_fraud"] == 0].index, size=35, replace=False)
    df_dirty.loc[miss_idx, "amount"] = np.nan

    neg_idx = rng.choice(df_dirty[df_dirty["is_fraud"] == 0].index, size=25, replace=False)
    df_dirty.loc[neg_idx, "amount"] = -1 * df_dirty.loc[neg_idx, "amount"].fillna(25.0).abs()

    # 5. Channel casing/whitespace inconsistencies (200 rows)
    case_idx = rng.choice(df_dirty.index, size=200, replace=False)
    df_dirty.loc[case_idx, "channel"] = df_dirty.loc[case_idx, "channel"].astype(str).str.lower() + " "

    # Shuffle raw export
    df_dirty = df_dirty.sample(frac=1.0, random_state=RANDOM_SEED).reset_index(drop=True)
    return df_dirty


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(RANDOM_SEED)
    cardholders = generate_cardholders(rng)
    merchants = generate_merchants(rng)
    txns_base = generate_transactions(rng, cardholders, merchants)
    txns_raw = inject_data_quality_issues(rng, txns_base)

    cardholders.to_csv(raw_dir / "cardholders.csv", index=False)
    merchants.to_csv(raw_dir / "merchants.csv", index=False)
    txns_raw.to_csv(raw_dir / "transactions_raw.csv", index=False)

    print(f"Generated cardholders: {len(cardholders):,}")
    print(f"Generated merchants:   {len(merchants):,}")
    print(f"Generated raw txns:    {len(txns_raw):,} (Fraud labels: {int(txns_raw['is_fraud'].sum()):,})")


if __name__ == "__main__":
    main()
