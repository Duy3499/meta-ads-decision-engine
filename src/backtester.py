import pandas as pd
import yaml
from typing import Dict, Any, Tuple
from src.signal_engineering import compute_signals
from src.rule_engine import evaluate_adset_rules


def run_backtest(df_raw: pd.DataFrame, cfg: Dict[str, Any]) -> Tuple[pd.DataFrame, Dict[str, float]]:
    df = compute_signals(
        df_raw,
        prior_spend=cfg["signals"]["bayesian_prior_spend"],
        prior_roas=cfg["signals"]["bayesian_prior_roas"],
    )
    alpha = float(cfg["backtest"]["diminishing_returns_alpha"])
    sim_records = []

    for adset_id, grp in df.groupby("adset_id"):
        grp = grp.sort_values("date").reset_index(drop=True)
        current_budget = float(grp.loc[0, "daily_budget"])
        is_paused = False

        for _, row in grp.iterrows():
            orig_budget = float(row["daily_budget"])
            orig_spend = float(row["spend"])
            orig_rev = float(row["revenue"])
            margin = float(row["gross_margin_rate"])

            if is_paused or orig_budget <= 0:
                sim_spend = 0.0
                sim_rev = 0.0
            else:
                ratio = current_budget / orig_budget
                sim_spend = orig_spend * ratio
                sim_rev = orig_rev * (ratio ** alpha)

            sim_profit = (sim_rev * margin) - sim_spend
            base_profit = (orig_rev * margin) - orig_spend

            # Make the t+1 day decision based on the current state
            row_dict = row.to_dict()
            row_dict["daily_budget"] = current_budget
            decision = evaluate_adset_rules(row_dict, cfg)

            sim_records.append(
                {
                    "date": row["date"],
                    "adset_id": adset_id,
                    "rule_id": decision.rule_id if not is_paused else "ALREADY_PAUSED",
                    "base_spend": orig_spend,
                    "base_rev": orig_rev,
                    "base_profit": base_profit,
                    "sim_spend": sim_spend,
                    "sim_rev": sim_rev,
                    "sim_profit": sim_profit,
                }
            )

            if decision.status == "PAUSED":
                is_paused = True
                current_budget = 0.0
            elif not is_paused:
                current_budget = decision.new_budget

    res_df = pd.DataFrame(sim_records)

    base_wasted = res_df.loc[res_df["base_profit"] < 0, "base_spend"].sum()
    sim_wasted = res_df.loc[res_df["sim_profit"] < 0, "sim_spend"].sum()

    summary = {
        "base_total_spend": round(res_df["base_spend"].sum(), 2),
        "sim_total_spend": round(res_df["sim_spend"].sum(), 2),
        "base_net_profit": round(res_df["base_profit"].sum(), 2),
        "sim_net_profit": round(res_df["sim_profit"].sum(), 2),
        "profit_lift_pct": round(
            ((res_df["sim_profit"].sum() - res_df["base_profit"].sum())
             / abs(res_df["base_profit"].sum())) * 100,
            2,
        ),
        "wasted_spend_reduction_pct": round(
            ((base_wasted - sim_wasted) / base_wasted) * 100, 2
        ) if base_wasted > 0 else 0.0,
        "base_blended_roas": round(res_df["base_rev"].sum() / res_df["base_spend"].sum(), 2),
        "sim_blended_roas": round(res_df["sim_rev"].sum() / res_df["sim_spend"].sum(), 2),
    }
    return res_df, summary


if __name__ == "__main__":
    with open("config/rules_config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    raw = pd.read_csv("data/raw/daily_adset_logs.csv")
    _, metrics = run_backtest(raw, config)
    for k, v in metrics.items():
        print(f"{k}: {v}")