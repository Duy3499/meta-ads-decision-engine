import numpy as np
import pytest
import yaml
from src.rule_engine import evaluate_adset_rules

VALID_RULE_IDS = {
    "P1_NO_DATA_HOLD",
    "P2_LEARNING_PROTECT",
    "P3_STOP_LOSS_PAUSE",
    "P4_SCALE_UP",
    "P5_SCALE_DOWN",
    "P6_DEFAULT_HOLD",
}


@pytest.fixture
def cfg():
    with open("config/rules_config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_p1_zero_spend_and_budget(cfg):
    row = {"spend": 0.0, "daily_budget": 100.0, "adset_age_days": 5, "spend_3d": 0.0, "roas_3d": 0.0, "conversions_3d": 0, "be_roas": 1.67}
    res = evaluate_adset_rules(row, cfg)
    assert res.rule_id == "P1_NO_DATA_HOLD"
    assert res.flag == "CHECK_DELIVERY"


def test_p4_exact_boundary_scale_up(cfg):
    be_roas = 1.60
    exact_thresh = be_roas * cfg["rules"]["scale_up_roas_mult"]  # 1.92
    base_row = {"spend": 100.0, "daily_budget": 100.0, "adset_age_days": 10, "spend_3d": 300.0, "conversions_3d": 3, "be_roas": be_roas}

    # Exactly at the boundary -> must enter SCALE_UP
    res_at = evaluate_adset_rules({**base_row, "roas_3d": exact_thresh}, cfg)
    assert res_at.rule_id == "P4_SCALE_UP"
    assert res_at.new_budget == 120.0

    # 1e-6 below the boundary -> must fall back to DEFAULT_HOLD
    res_below = evaluate_adset_rules({**base_row, "roas_3d": exact_thresh - 1e-6}, cfg)
    assert res_below.rule_id == "P6_DEFAULT_HOLD"


def test_budget_cap_and_floor_enforcement(cfg):
    # Test 1000 ceiling
    high_row = {"spend": 950.0, "daily_budget": 950.0, "adset_age_days": 10, "spend_3d": 2800.0, "roas_3d": 3.0, "conversions_3d": 10, "be_roas": 1.67}
    res_high = evaluate_adset_rules(high_row, cfg)
    assert res_high.new_budget == cfg["rules"]["max_budget_cap"]

    # Test 20 floor
    low_row = {"spend": 21.0, "daily_budget": 21.0, "adset_age_days": 10, "spend_3d": 63.0, "roas_3d": 1.5, "conversions_3d": 1, "be_roas": 1.67}
    res_low = evaluate_adset_rules(low_row, cfg)
    assert res_low.rule_id == "P5_SCALE_DOWN"
    assert res_low.new_budget == cfg["rules"]["min_budget_floor"]


def test_fuzz_no_overlaps_and_complete_coverage(cfg):
    rng = np.random.default_rng(123)
    for _ in range(5000):
        row = {
            "spend": float(rng.choice([0.0, rng.uniform(0.1, 500.0)])),
            "daily_budget": float(rng.uniform(0.0, 1200.0)),
            "adset_age_days": int(rng.integers(0, 30)),
            "spend_3d": float(rng.uniform(0.0, 1500.0)),
            "roas_3d": float(rng.uniform(0.0, 5.0)),
            "conversions_3d": int(rng.integers(0, 20)),
            "be_roas": float(rng.uniform(1.3, 2.5)),
        }
        res = evaluate_adset_rules(row, cfg)
        assert res.rule_id in VALID_RULE_IDS
        assert res.new_budget >= 0.0