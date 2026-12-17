import copy
import yaml
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from pathlib import Path
from src.backtester import run_backtest


def run_sensitivity_grid(
    df_raw: pd.DataFrame,
    base_cfg: dict,
    roas_mults=(1.10, 1.15, 1.20, 1.25, 1.30),
    scale_pcts=(0.10, 0.15, 0.20, 0.25, 0.30),
    output_img: str = "data/processed/sensitivity_heatmap.png",
) -> pd.DataFrame:
    results = []
    for rm in roas_mults:
        for sp in scale_pcts:
            cfg = copy.deepcopy(base_cfg)
            cfg["rules"]["scale_up_roas_mult"] = rm
            cfg["rules"]["scale_up_pct"] = sp
            _, summary = run_backtest(df_raw, cfg)
            results.append(
                {
                    "scale_up_roas_mult": rm,
                    "scale_up_pct": sp,
                    "sim_net_profit": summary["sim_net_profit"],
                    "wasted_spend_reduction_pct": summary["wasted_spend_reduction_pct"],
                }
            )

    grid_df = pd.DataFrame(results)
    pivot = grid_df.pivot(
        index="scale_up_pct", columns="scale_up_roas_mult", values="sim_net_profit"
    )

    Path(output_img).parent.mkdir(parents=True, exist_ok=True)
    plt.figure(figsize=(8, 5))
    sns.heatmap(pivot, annot=True, fmt=",.0f", cmap="YlGnBu")
    plt.title("Sensitivity Analysis: Simulated Net Profit ($)")
    plt.xlabel("Scale-Up ROAS Multiplier (x Break-even ROAS)")
    plt.ylabel("Scale-Up Budget Increase (%)")
    plt.tight_layout()
    plt.savefig(output_img, dpi=150)
    plt.close()

    return pivot


if __name__ == "__main__":
    with open("config/rules_config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    raw = pd.read_csv("data/raw/daily_adset_logs.csv")
    pivot_tbl = run_sensitivity_grid(raw, config)
    print(pivot_tbl)
    print("Saved heatmap -> data/processed/sensitivity_heatmap.png")