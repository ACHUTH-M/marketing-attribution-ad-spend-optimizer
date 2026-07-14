from __future__ import annotations

from pathlib import Path
import random
import sqlite3

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "marketing_campaign_synthetic.csv"
CLEAN_PATH = ROOT / "data" / "cleaned" / "marketing_campaign_cleaned.csv"
SUMMARY_PATH = ROOT / "data" / "processed" / "channel_attribution_summary.csv"
RECOMMENDATION_PATH = ROOT / "data" / "processed" / "budget_reallocation_recommendation.csv"
DB_PATH = ROOT / "data" / "processed" / "marketing_attribution.sqlite"
CHANNELS = ["Paid Search", "Social", "Email", "Affiliate", "Direct"]
COST_MEAN = {"Paid Search": 1.85, "Social": 1.2, "Email": 0.18, "Affiliate": 1.05, "Direct": 0.08}
CONVERSION_LIFT = {"Paid Search": 0.05, "Social": 0.025, "Email": 0.04, "Affiliate": 0.035, "Direct": 0.03}


def generate_synthetic_data(path: Path = RAW_PATH, users: int = 3000, seed: int = 42) -> pd.DataFrame:
    random.seed(seed)
    rows = []
    start = pd.Timestamp("2026-01-01")
    for user_num in range(1, users + 1):
        journey_length = random.choices([1, 2, 3, 4, 5], weights=[18, 27, 25, 18, 12])[0]
        first_day = random.randint(0, 88)
        journey_channels = random.choices(CHANNELS, weights=[30, 25, 18, 14, 13], k=journey_length)
        base_prob = 0.025 + sum(CONVERSION_LIFT[ch] for ch in set(journey_channels))
        converted = random.random() < min(base_prob, 0.34)
        revenue = round(random.uniform(45, 260), 2) if converted else 0.0
        for step, channel in enumerate(journey_channels):
            timestamp = start + pd.Timedelta(days=first_day + step * random.randint(1, 5), hours=random.randint(8, 21))
            cost = max(0.01, random.gauss(COST_MEAN[channel], COST_MEAN[channel] * 0.28))
            is_last = step == journey_length - 1
            rows.append({
                "user_id": f"U{user_num:05d}",
                "channel": channel,
                "timestamp": timestamp.isoformat(),
                "cost": round(cost, 2),
                "conversion_flag": 1 if converted and is_last else 0,
                "revenue": revenue if converted and is_last else 0.0,
            })
    df = pd.DataFrame(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df


def load_or_generate_raw() -> pd.DataFrame:
    if RAW_PATH.exists():
        return pd.read_csv(RAW_PATH)
    return generate_synthetic_data()


def clean_events(df: pd.DataFrame) -> pd.DataFrame:
    required = {"user_id", "channel", "timestamp", "cost", "conversion_flag", "revenue"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")
    cleaned = df.copy()
    cleaned["user_id"] = cleaned["user_id"].astype(str).str.strip()
    cleaned["channel"] = cleaned["channel"].astype(str).str.strip()
    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"], errors="coerce")
    cleaned["cost"] = pd.to_numeric(cleaned["cost"], errors="coerce").fillna(0).clip(lower=0)
    cleaned["conversion_flag"] = pd.to_numeric(cleaned["conversion_flag"], errors="coerce").fillna(0).astype(int).clip(0, 1)
    cleaned["revenue"] = pd.to_numeric(cleaned["revenue"], errors="coerce").fillna(0).clip(lower=0)
    cleaned = cleaned.dropna(subset=["user_id", "channel", "timestamp"])
    cleaned = cleaned[cleaned["channel"].isin(CHANNELS)]
    cleaned = cleaned.sort_values(["user_id", "timestamp"]).reset_index(drop=True)
    CLEAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(CLEAN_PATH, index=False)
    return cleaned


def build_attribution(cleaned: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    spend = cleaned.groupby("channel", as_index=False).agg(spend=("cost", "sum"), touchpoints=("user_id", "count"))
    converted_users = cleaned.loc[cleaned["conversion_flag"] == 1, ["user_id", "revenue"]]
    journeys = cleaned.merge(converted_users, on="user_id", how="inner", suffixes=("", "_conversion"))

    last_touch_idx = journeys.sort_values(["user_id", "timestamp"]).groupby("user_id").tail(1).index
    last_click = journeys.loc[last_touch_idx].groupby("channel", as_index=False).agg(
        last_click_conversions=("user_id", "nunique"),
        last_click_revenue=("revenue_conversion", "sum"),
    )

    journey_sizes = journeys.groupby("user_id")["channel"].transform("count")
    journeys["linear_conversion_credit"] = 1 / journey_sizes
    journeys["linear_revenue_credit"] = journeys["revenue_conversion"] / journey_sizes
    linear = journeys.groupby("channel", as_index=False).agg(
        linear_conversions=("linear_conversion_credit", "sum"),
        linear_revenue=("linear_revenue_credit", "sum"),
    )

    summary = spend.merge(last_click, on="channel", how="left").merge(linear, on="channel", how="left").fillna(0)
    summary["last_click_roas"] = summary["last_click_revenue"] / summary["spend"]
    summary["linear_roas"] = summary["linear_revenue"] / summary["spend"]
    money_cols = ["spend", "last_click_revenue", "linear_revenue", "last_click_roas", "linear_roas"]
    summary[money_cols] = summary[money_cols].round(2)
    summary[["linear_conversions"]] = summary[["linear_conversions"]].round(2)
    summary = summary.sort_values("linear_roas", ascending=False)

    best = summary.iloc[0]
    worst = summary.iloc[-1]
    shift_budget = round(worst["spend"] * 0.10, 2)
    projected_lift = round(shift_budget * max(best["linear_roas"] - worst["linear_roas"], 0), 2)
    recommendation = pd.DataFrame([{
        "move_budget_from": worst["channel"],
        "move_budget_to": best["channel"],
        "budget_to_move": shift_budget,
        "from_linear_roas": worst["linear_roas"],
        "to_linear_roas": best["linear_roas"],
        "projected_revenue_lift": projected_lift,
        "recommendation": f"Move 10% of {worst['channel']} spend to {best['channel']} and monitor conversion quality.",
    }])
    return summary, recommendation


def save_sqlite(cleaned: pd.DataFrame, summary: pd.DataFrame, recommendation: pd.DataFrame) -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as con:
        cleaned.to_sql("cleaned_campaign_events", con, if_exists="replace", index=False)
        summary.to_sql("channel_attribution_summary", con, if_exists="replace", index=False)
        recommendation.to_sql("budget_reallocation_recommendation", con, if_exists="replace", index=False)


def main() -> None:
    raw = load_or_generate_raw()
    cleaned = clean_events(raw)
    summary, recommendation = build_attribution(cleaned)
    SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(SUMMARY_PATH, index=False)
    recommendation.to_csv(RECOMMENDATION_PATH, index=False)
    save_sqlite(cleaned, summary, recommendation)
    print(f"raw: {RAW_PATH}")
    print(f"cleaned: {CLEAN_PATH}")
    print(f"summary: {SUMMARY_PATH}")
    print(f"recommendation: {RECOMMENDATION_PATH}")


if __name__ == "__main__":
    main()
