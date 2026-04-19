from __future__ import annotations

from typing import Iterable

import numpy as np
from scipy import stats
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import proportion_effectsize, proportions_ztest


def z_test_proportions(success_a: int, total_a: int, success_b: int, total_b: int) -> dict[str, float]:
    stat, p_value = proportions_ztest(
        count=np.array([success_a, success_b]),
        nobs=np.array([total_a, total_b]),
    )
    rate_a = success_a / total_a if total_a else 0.0
    rate_b = success_b / total_b if total_b else 0.0
    absolute_lift = rate_b - rate_a
    relative_lift = absolute_lift / rate_a if rate_a else 0.0

    pooled = (success_a + success_b) / (total_a + total_b)
    se = np.sqrt(pooled * (1 - pooled) * ((1 / total_a) + (1 / total_b)))
    ci_low = absolute_lift - 1.96 * se
    ci_high = absolute_lift + 1.96 * se

    return {
        "control_rate": rate_a,
        "treatment_rate": rate_b,
        "absolute_lift": absolute_lift,
        "relative_lift": relative_lift,
        "statistic": float(stat),
        "p_value": float(p_value),
        "ci_low": float(ci_low),
        "ci_high": float(ci_high),
    }


def welch_t_test(sample_a: Iterable[float], sample_b: Iterable[float]) -> dict[str, float]:
    arr_a = np.asarray(list(sample_a), dtype=float)
    arr_b = np.asarray(list(sample_b), dtype=float)
    stat, p_value = stats.ttest_ind(arr_a, arr_b, equal_var=False, nan_policy="omit")

    mean_a = float(np.nanmean(arr_a))
    mean_b = float(np.nanmean(arr_b))
    diff = mean_b - mean_a

    return {
        "control_mean": mean_a,
        "treatment_mean": mean_b,
        "absolute_lift": diff,
        "relative_lift": (diff / mean_a) if mean_a else 0.0,
        "statistic": float(stat),
        "p_value": float(p_value),
    }


def bootstrap_mean_difference(
    sample_a: Iterable[float],
    sample_b: Iterable[float],
    iterations: int = 4_000,
    seed: int = 42,
) -> dict[str, float]:
    arr_a = np.asarray(list(sample_a), dtype=float)
    arr_b = np.asarray(list(sample_b), dtype=float)
    rng = np.random.default_rng(seed)
    lifts = np.empty(iterations, dtype=float)

    for index in range(iterations):
        boot_a = rng.choice(arr_a, size=len(arr_a), replace=True)
        boot_b = rng.choice(arr_b, size=len(arr_b), replace=True)
        lifts[index] = np.mean(boot_b) - np.mean(boot_a)

    low, high = np.quantile(lifts, [0.025, 0.975])
    return {
        "bootstrap_low": float(low),
        "bootstrap_high": float(high),
        "bootstrap_mean": float(np.mean(lifts)),
    }


def minimum_detectable_effect(
    baseline_rate: float,
    sample_size_per_group: int,
    alpha: float = 0.05,
    power: float = 0.80,
) -> float:
    effect_size = NormalIndPower().solve_power(
        nobs1=sample_size_per_group,
        alpha=alpha,
        power=power,
        ratio=1.0,
        alternative="two-sided",
    )

    grid = np.linspace(baseline_rate, min(0.999, baseline_rate + 0.25), 5_000)
    distances = np.abs(
        np.abs(proportion_effectsize(baseline_rate, grid)) - abs(effect_size)
    )
    target_rate = float(grid[int(np.argmin(distances))])
    return float(target_rate - baseline_rate)

