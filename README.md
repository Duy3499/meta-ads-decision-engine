# Meta Ads Rule-Based Automation & Backtesting Engine

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![Pytest](https://img.shields.io/badge/Tests-Pytest%20Passing-brightgreen?logo=pytest&logoColor=white)
![Domain](https://img.shields.io/badge/Domain-AdTech%20%7C%20Decision%20Science-orange)

An end-to-end **Decision Science & Ad-Tech Automation** pipeline designed for Direct-to-Consumer (D2C) Meta Ads performance management. This project transforms noisy daily campaign signals into deterministic budget allocation rules, validates rule safety via automated unit & fuzz testing, and proves financial impact through historical backtesting and parameter sensitivity analysis before deploying changes to real ad spend.

---

## 1. Business Problem

Managing hundreds of Meta Ad Sets manually is slow and prone to emotional bias. However, naive automation rules built on single-day ROAS often fail in production due to:
* **High Daily Volatility & Small Sample Sizes:** Cutting a high-potential ad set prematurely after one low-conversion day.
* **Margin Blindness:** Optimizing for a fixed ROAS target (e.g., `2.0x`) ignores product-level gross margins, leading to unprofitable scaling.
* **Rule Overlaps & Edge Cases:** Unhandled boundary conditions (`spend = 0`, exact threshold matches, missing caps/floors) causing unexpected budget spikes or silent crashes.
* **Parameter Overfitting:** Deploying thresholds that worked on one historical snapshot but collapse when CPM or CVR shifts.

This repository solves these challenges with a modular, config-driven, and fully tested decision engine.

---

## 2. Executive Summary (Backtest Results)


| Metric | Baseline (Static Budget) | Rule Engine (Simulated) | Impact |
| :--- | :---: | :---: | :---: |
| **Total Ad Spend ($)** | `$17,660.25` | `$13,442.50` | `-23.9%` |
| **Net Profit / Contribution Margin ($)** | `-$3,035.25` | `-$2,021.33` | **`+33.4%`** |
| **Blended ROAS** | `1.38x` | `1.42x` | **`+0.04x`** |
| **Wasted Spend Reduction** | — | — | **`-24.42%`** |
| **Unit & Fuzz Test Coverage** | — | `4/4 Suites (5,000+ Fuzz Cases)` | **100% Pass** |

---

## 3. System Architecture & Pipeline Flow

```text
config/rules_config.yaml (Thresholds, Caps, Gross Margin, Alpha)
           │
           ▼
┌──────────────────────────────────────────────────────────┐
│ 1. DATA LAYER (kaggle_adapter.py)   │
│    Standardized daily_adset_logs.csv (60d / 30d series)  │
└──────────────────────────┬───────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│ 2. SIGNAL ENGINEERING (signal_engineering.py)            │
│    Rolling 3d/7d ROAS, Bayesian Smoothing, Break-Even    │
└──────────────────────────┬───────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│ 3. DETERMINISTIC RULE ENGINE (rule_engine.py)            │
│    Strict Priority Waterfall (P1 -> P6) + Pytest Suite   │
└──────────────────────────┬───────────────────────────────┘
                           ▼
┌──────────────────────────────────────────────────────────┐
│ 4. BACKTESTER & SENSITIVITY (backtester.py / sensitivity)│
│    Diminishing Returns Simulation + Profit Heatmap       │
└──────────────────────────────────────────────────────────┘