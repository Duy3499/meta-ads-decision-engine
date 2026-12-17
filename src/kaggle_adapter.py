import numpy as np
import pandas as pd
from pathlib import Path


def convert_kaggle_to_daily_logs(
    input_path: str = "data/raw/data.csv",
    output_path: str = "data/raw/daily_adset_logs.csv",
    n_days: int = 30,
    start_date: str = "2026-01-01",
    aov: float = 65.0,
    gross_margin_rate: float = 0.60,
    min_total_spend: float = 50.0,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Convert data.csv (from Kaggle) to schema
    daily_adset_logs.csv (a multi-day time series) for the Rule Engine & Backtester.
    """
    raw = pd.read_csv(input_path)
    raw = raw[(raw["fb_campaign_id"] != "F") & (raw["fb_campaign_id"] != "M")]

    # 1. Aggregate to the Ad Set level (fb_campaign_id)
    adsets = (
        raw.groupby(["campaign_id", "fb_campaign_id"], as_index=False)
        .agg(
            total_impressions=("impressions", "sum"),
            total_clicks=("clicks", "sum"),
            total_spend=("spent", "sum"),
            total_conversions=("approved_conversion", "sum"),
        )
    )

    # Filter ad sets with minimum spend to avoid entirely zero-valued series
    adsets = adsets[adsets["total_spend"] >= min_total_spend].reset_index(drop=True)

    rng = np.random.default_rng(seed)
    dates = pd.date_range(start_date, periods=n_days, freq="D")
    rows = []

    # 2. Distribute totals into an n_days-day series using the Dirichlet distribution
    for _, row in adsets.iterrows():
        campaign_id = f"camp_{str(row['campaign_id'])}"
        adset_id = f"adset_{str(row['fb_campaign_id'])}"

        # Create daily allocation weights (sum = 1.0)
        weights = rng.dirichlet(np.ones(n_days) * 2.5)

        daily_spends = np.round(row["total_spend"] * weights, 2)
        daily_impr = np.round(row["total_impressions"] * weights).astype(int)
        daily_clicks = np.round(row["total_clicks"] * weights).astype(int)

        # Distribute discrete conversions (Multinomial) according to daily spend
        total_conv = int(row["total_conversions"])
        if total_conv > 0:
            daily_convs = rng.multinomial(total_conv, weights)
        else:
            daily_convs = np.zeros(n_days, dtype=int)

        # Set the daily budget 10% above the average daily spend
        avg_spend = row["total_spend"] / n_days
        daily_budget = round(max(20.0, avg_spend * 1.10), 2)

        for day_idx, dt in enumerate(dates):
            conv = int(daily_convs[day_idx])
            rev = round(conv * aov, 2)

            rows.append(
                {
                    "date": dt.strftime("%Y-%m-%d"),
                    "campaign_id": campaign_id,
                    "adset_id": adset_id,
                    "daily_budget": daily_budget,
                    "spend": float(daily_spends[day_idx]),
                    "impressions": int(daily_impr[day_idx]),
                    "clicks": int(daily_clicks[day_idx]),
                    "conversions": conv,
                    "revenue": rev,
                    "gross_margin_rate": gross_margin_rate,
                    "adset_age_days": day_idx + 1,
                }
            )

    df_out = pd.DataFrame(rows)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df_out.to_csv(output_path, index=False)
    return df_out


if __name__ == "__main__":
    df_daily = convert_kaggle_to_daily_logs()
    print(
        f"Converted Kaggle data -> {len(df_daily):,} rows "
        f"({df_daily['adset_id'].nunique()} ad sets x 30 days)"
    )