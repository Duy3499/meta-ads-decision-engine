import numpy as np
import pandas as pd
from pathlib import Path


def generate_d2c_adset_data(
    n_adsets: int = 50,
    n_days: int = 60,
    seed: int = 42,
    output_path: str = "data/raw/daily_adset_logs.csv",
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2026-01-01", periods=n_days, freq="D")
    rows = []

    for i in range(n_adsets):
        adset_id = f"adset_{i+1:03d}"
        campaign_id = f"camp_{(i // 5) + 1:02d}"
        gross_margin = float(rng.choice([0.55, 0.60, 0.65]))
        init_budget = float(rng.choice([50.0, 100.0, 150.0, 200.0]))

        # Classify ad set quality: 30% Winner, 40% Average, 30% Loser
        tier = rng.choice(["winner", "average", "loser"], p=[0.3, 0.4, 0.3])
        base_roas = {"winner": 2.4, "average": 1.7, "loser": 0.9}[tier]
        aov = float(rng.uniform(45.0, 85.0))

        for day_idx, dt in enumerate(dates):
            # Simulate slight ad fatigue over time
            fatigue = max(0.75, 1.0 - 0.003 * day_idx)
            # 2% probability of a delivery error (spend = 0)
            if rng.random() < 0.02:
                spend = 0.0
            else:
                pacing = rng.uniform(0.85, 1.05)
                spend = round(init_budget * pacing, 2)

            cpm = rng.uniform(8.0, 18.0)
            impressions = int((spend / cpm) * 1000) if spend > 0 else 0
            ctr = rng.uniform(0.01, 0.03)
            clicks = int(impressions * ctr)

            # Generate revenue with high lognormal noise
            daily_roas = max(0.0, base_roas * fatigue * rng.lognormal(0.0, 0.25))
            revenue = round(spend * daily_roas, 2) if spend > 0 else 0.0
            conversions = int(round(revenue / aov)) if revenue > 0 else 0

            rows.append(
                {
                    "date": dt.strftime("%Y-%m-%d"),
                    "campaign_id": campaign_id,
                    "adset_id": adset_id,
                    "daily_budget": init_budget,
                    "spend": spend,
                    "impressions": impressions,
                    "clicks": clicks,
                    "conversions": conversions,
                    "revenue": revenue,
                    "gross_margin_rate": gross_margin,
                    "adset_age_days": day_idx + 1,
                }
            )

    df = pd.DataFrame(rows)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    df_out = generate_d2c_adset_data()
    print(f"Generated {len(df_out):,} rows -> data/raw/daily_adset_logs.csv")