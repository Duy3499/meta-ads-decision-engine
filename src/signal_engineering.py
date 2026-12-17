import numpy as np
import pandas as pd


def compute_signals(
    df: pd.DataFrame,
    prior_spend: float = 100.0,
    prior_roas: float = 1.80,
) -> pd.DataFrame:
    data = df.sort_values(["adset_id", "date"]).copy()
    grp = data.groupby("adset_id", group_keys=False)

    # Rolling 3-day & 7-day sums
    data["spend_3d"] = grp["spend"].transform(lambda s: s.rolling(3, min_periods=1).sum())
    data["rev_3d"] = grp["revenue"].transform(lambda s: s.rolling(3, min_periods=1).sum())
    data["conversions_3d"] = grp["conversions"].transform(lambda s: s.rolling(3, min_periods=1).sum())

    data["spend_7d"] = grp["spend"].transform(lambda s: s.rolling(7, min_periods=1).sum())
    data["rev_7d"] = grp["revenue"].transform(lambda s: s.rolling(7, min_periods=1).sum())

    # Safe division for 3-day ROAS
    data["roas_3d"] = np.where(data["spend_3d"] > 0, data["rev_3d"] / data["spend_3d"], 0.0)

    # Bayesian-smoothed ROAS (reduces noise for new ad sets with little spend)
    data["roas_smoothed"] = (data["rev_7d"] + prior_spend * prior_roas) / (
        data["spend_7d"] + prior_spend
    )

    # Spend pacing ratio
    data["spend_pacing"] = np.where(
        data["daily_budget"] > 0, data["spend"] / data["daily_budget"], 0.0
    )

    # Break-even ROAS & actual net profit
    data["be_roas"] = np.where(
        data["gross_margin_rate"] > 0, 1.0 / data["gross_margin_rate"], np.inf
    )
    data["net_profit"] = (data["revenue"] * data["gross_margin_rate"]) - data["spend"]

    return data