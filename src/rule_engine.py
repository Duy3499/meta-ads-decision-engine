from dataclasses import dataclass
from typing import Dict, Any


@dataclass(frozen=True)
class RuleDecision:
    rule_id: str
    action: str
    new_budget: float
    status: str
    flag: str = ""


def evaluate_adset_rules(row: Dict[str, Any], cfg: Dict[str, Any]) -> RuleDecision:
    """
    Evaluate one ad set data row according to the absolute P1 -> P6 priority order.
    All boundary values use closed inequality pairs (< and >=).
    """
    r_cfg = cfg["rules"]
    target_cpa = float(cfg["business"]["target_cpa"])

    spend = float(row.get("spend", 0.0) or 0.0)
    daily_budget = float(row.get("daily_budget", 0.0) or 0.0)
    adset_age = int(row.get("adset_age_days", 0) or 0)
    spend_3d = float(row.get("spend_3d", 0.0) or 0.0)
    roas_3d = float(row.get("roas_3d", 0.0) or 0.0)
    conv_3d = int(row.get("conversions_3d", 0) or 0)
    be_roas = float(row.get("be_roas", 1.0 / cfg["business"]["default_gross_margin"]))

    # P1: Missing data / delivery error
    if spend <= 0.0 or daily_budget <= 0.0:
        return RuleDecision(
            rule_id="P1_NO_DATA_HOLD",
            action="HOLD",
            new_budget=max(0.0, daily_budget),
            status="ACTIVE",
            flag="CHECK_DELIVERY",
        )

    # P2: Protect the Learning Phase
    if adset_age < r_cfg["learning_age_days"] and spend_3d < (
        r_cfg["learning_spend_cpa_mult"] * target_cpa
    ):
        return RuleDecision(
            rule_id="P2_LEARNING_PROTECT",
            action="HOLD",
            new_budget=daily_budget,
            status="ACTIVE",
        )

    # P3: Stop-loss
    stop_loss_thresh = be_roas * r_cfg["stop_loss_roas_mult"]
    if spend_3d >= (r_cfg["learning_spend_cpa_mult"] * target_cpa) and roas_3d < stop_loss_thresh:
        return RuleDecision(
            rule_id="P3_STOP_LOSS_PAUSE",
            action="PAUSE",
            new_budget=0.0,
            status="PAUSED",
        )

    # P4: Scale up budget with a ceiling
    scale_up_thresh = be_roas * r_cfg["scale_up_roas_mult"]
    if roas_3d >= scale_up_thresh and conv_3d >= r_cfg["scale_up_min_conv_3d"]:
        proposed = daily_budget * (1.0 + r_cfg["scale_up_pct"])
        capped = min(proposed, float(r_cfg["max_budget_cap"]))
        return RuleDecision(
            rule_id="P4_SCALE_UP",
            action="SCALE_UP",
            new_budget=round(capped, 2),
            status="ACTIVE",
        )

    # P5: Scale down budget with a floor
    if stop_loss_thresh <= roas_3d < be_roas:
        proposed = daily_budget * (1.0 - r_cfg["scale_down_pct"])
        floored = max(proposed, float(r_cfg["min_budget_floor"]))
        return RuleDecision(
            rule_id="P5_SCALE_DOWN",
            action="SCALE_DOWN",
            new_budget=round(floored, 2),
            status="ACTIVE",
        )

    # P6: Default hold (mandatory fallback)
    return RuleDecision(
        rule_id="P6_DEFAULT_HOLD",
        action="HOLD",
        new_budget=daily_budget,
        status="ACTIVE",
    )