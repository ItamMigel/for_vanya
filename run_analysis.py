from __future__ import annotations

import argparse
from pathlib import Path

from src.analytics import (
    build_channel_unit_economics,
    build_experiment_readout,
    build_retention_cohorts,
    build_user_growth_mart,
    load_data,
)
from src.config import load_settings
from src.stats import bootstrap_mean_difference, minimum_detectable_effect, welch_t_test, z_test_proportions
from src.synthetic_data import CONTROL_VARIANT, TREATMENT_VARIANT


def parse_args() -> argparse.Namespace:
    settings = load_settings()
    parser = argparse.ArgumentParser(description="Build the experiment readout and product analytics report.")
    parser.add_argument("--data-dir", default=str(settings.data_dir), help="Directory with generated CSV files.")
    parser.add_argument(
        "--report-path",
        default=str(settings.report_dir / "retention_growth_lab_report.md"),
        help="Markdown file for the final readout.",
    )
    return parser.parse_args()


def dataframe_to_markdown(df, max_rows: int = 10) -> str:
    preview = df.head(max_rows).copy()
    columns = list(preview.columns)
    header = "| " + " | ".join(str(column) for column in columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    rows = [
        "| " + " | ".join(str(value) for value in row) + " |"
        for row in preview.itertuples(index=False, name=None)
    ]
    return "\n".join([header, separator, *rows])


def main() -> None:
    args = parse_args()
    dataset = load_data(args.data_dir)
    user_growth_mart = build_user_growth_mart(dataset)
    retention = build_retention_cohorts(user_growth_mart)
    experiment = build_experiment_readout(user_growth_mart)
    channel_economics = build_channel_unit_economics(dataset, user_growth_mart)

    control = user_growth_mart[user_growth_mart["variant"] == CONTROL_VARIANT].copy()
    treatment = user_growth_mart[user_growth_mart["variant"] == TREATMENT_VARIANT].copy()

    first_order_test = z_test_proportions(
        int(control["first_order_d7"].sum()),
        len(control),
        int(treatment["first_order_d7"].sum()),
        len(treatment),
    )
    retention_test = z_test_proportions(
        int(control["retained_d30"].sum()),
        len(control),
        int(treatment["retained_d30"].sum()),
        len(treatment),
    )
    margin_test = welch_t_test(control["contribution_margin_30d"], treatment["contribution_margin_30d"])
    margin_bootstrap = bootstrap_mean_difference(
        control["contribution_margin_30d"],
        treatment["contribution_margin_30d"],
    )
    mde = minimum_detectable_effect(
        baseline_rate=first_order_test["control_rate"],
        sample_size_per_group=min(len(control), len(treatment)),
    )

    decision = "Launch treatment to 100%."
    decision_rationale = (
        "Primary conversion metric and D30 retention both improved with statistical confidence, "
        "and 30-day contribution margin also stayed favorable."
    )
    follow_up = (
        "Monitor guardrails weekly and re-cut the result by device, city and acquisition channel."
    )

    if margin_bootstrap["bootstrap_high"] < 0:
        decision = "Do not roll out the current treatment."
        decision_rationale = (
            "The bundle improves early conversion, but the 30-day contribution margin is structurally worse."
        )
        follow_up = (
            "Split the bundle into two follow-up tests: one for the smart feed itself and one for the free-delivery "
            "incentive, so you can isolate where value is created and where promo burn destroys payback."
        )
    elif first_order_test["p_value"] >= 0.05 or retention_test["p_value"] >= 0.05:
        decision = "Keep treatment in test mode."
        decision_rationale = "Observed uplift is directionally positive, but the test is not conclusive yet."
        follow_up = "Collect more data or reduce noise with CUPED / stratification before deciding on rollout."
    elif margin_bootstrap["bootstrap_low"] < 0:
        decision = "Roll out gradually with finance guardrails."
        decision_rationale = (
            "Growth metrics improved, but the contribution margin confidence interval still crosses zero."
        )
        follow_up = "Launch on the highest-quality segments first and monitor promo burn every week."

    report_path = Path(args.report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)

    report = f"""# Retention & Growth Lab Readout

## 1. What This Pipeline Does
This repository now works as an end-to-end product analytics case:
- `data_generator.py` creates a consistent synthetic dataset with lifecycle segments, acquisition channels, delivery quality, promotions and a clean onboarding A/B test.
- `sql/` contains the warehouse layer for schema creation, ingestion, retention cohorts, experiment readouts and channel economics.
- `run_analysis.py` rebuilds the main product readout locally from CSV data and produces this decision memo.

## 2. Dataset Snapshot
- Users: {len(dataset["users"]):,}
- Orders: {len(dataset["orders"]):,}
- Sessions (`app_open` events): {(dataset["events"]["event_type"] == "app_open").sum():,}
- Primary experiment: `onboarding_bundle_v1`
- Variants: `control` vs `smart_feed_free_delivery`

## 3. Experiment Readout
{dataframe_to_markdown(experiment)}

### Statistical Tests
- `first_order_d7`: control = {first_order_test["control_rate"]:.2%}, treatment = {first_order_test["treatment_rate"]:.2%}, absolute lift = {first_order_test["absolute_lift"]:.2%}, p-value = {first_order_test["p_value"]:.4f}
- `retained_d30`: control = {retention_test["control_rate"]:.2%}, treatment = {retention_test["treatment_rate"]:.2%}, absolute lift = {retention_test["absolute_lift"]:.2%}, p-value = {retention_test["p_value"]:.4f}
- `contribution_margin_30d`: control = {margin_test["control_mean"]:.2f}, treatment = {margin_test["treatment_mean"]:.2f}, absolute lift = {margin_test["absolute_lift"]:.2f}, p-value = {margin_test["p_value"]:.4f}
- Margin bootstrap 95% CI: [{margin_bootstrap["bootstrap_low"]:.2f}, {margin_bootstrap["bootstrap_high"]:.2f}]
- MDE for `first_order_d7` at current sample size: {mde:.2%} absolute

## 4. Cohort Retention
{dataframe_to_markdown(retention.sort_values(["cohort_week", "variant"]))}

## 5. Channel Unit Economics
{dataframe_to_markdown(channel_economics)}

## 6. Product Decision
- Recommendation: **{decision}**
- Rationale: {decision_rationale}
- Next step: {follow_up}
- Suggested guardrails for production rollout:
  - keep `cancel_rate_30d` below the control benchmark;
  - monitor promo burn and 30-day contribution margin by channel;
  - re-check lift by acquisition channel and device after full rollout.

## 7. How To Navigate The Code
- `src/synthetic_data.py`: synthetic product model and experiment simulation.
- `src/analytics.py`: user-level marts for retention, experiment analysis and channel economics.
- `src/stats.py`: z-tests, Welch t-tests, bootstrap confidence intervals and MDE.
- `sql/03_retention_cohorts.sql`: exact-day retention cohorts from event activity.
- `sql/04_experiment_readout.sql`: warehouse-friendly experiment readout.
- `sql/05_growth_accounting.sql`: acquisition quality and payback by channel.
"""

    report_path.write_text(report)
    print(f"Report written to {report_path}")


if __name__ == "__main__":
    main()
