# Retention & Growth Lab Readout

## 1. What This Pipeline Does
This repository now works as an end-to-end product analytics case:
- `data_generator.py` creates a consistent synthetic dataset with lifecycle segments, acquisition channels, delivery quality, promotions and a clean onboarding A/B test.
- `sql/` contains the warehouse layer for schema creation, ingestion, retention cohorts, experiment readouts and channel economics.
- `run_analysis.py` rebuilds the main product readout locally from CSV data and produces this decision memo.

## 2. Dataset Snapshot
- Users: 5,000
- Orders: 11,396
- Sessions (`app_open` events): 33,714
- Primary experiment: `onboarding_bundle_v1`
- Variants: `control` vs `smart_feed_free_delivery`

## 3. Experiment Readout
| variant | users | first_order_d7 | retained_d30 | successful_orders_30d | gmv_30d | discount_30d | contribution_margin_30d | cancel_rate_30d | late_delivery_share_30d |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 2505 | 63.75 | 4.67 | 1.51 | 2120.75 | 16.56 | 530.68 | 3.2 | 37.16 |
| smart_feed_free_delivery | 2495 | 71.1 | 4.37 | 1.76 | 2460.22 | 196.54 | 439.88 | 3.38 | 38.25 |

### Statistical Tests
- `first_order_d7`: control = 63.75%, treatment = 71.10%, absolute lift = 7.35%, p-value = 0.0000
- `retained_d30`: control = 4.67%, treatment = 4.37%, absolute lift = -0.30%, p-value = 0.6074
- `contribution_margin_30d`: control = 530.68, treatment = 439.88, absolute lift = -90.80, p-value = 0.0000
- Margin bootstrap 95% CI: [-120.16, -61.94]
- MDE for `first_order_d7` at current sample size: 3.77% absolute

## 4. Cohort Retention
| cohort_week | variant | users | retention_d1_pct | retention_d7_pct | retention_d14_pct | retention_d30_pct |
| --- | --- | --- | --- | --- | --- | --- |
| 2024-12-30 00:00:00 | control | 121 | 88.43 | 14.05 | 10.74 | 3.31 |
| 2024-12-30 00:00:00 | smart_feed_free_delivery | 136 | 83.09 | 18.38 | 16.91 | 7.35 |
| 2025-01-06 00:00:00 | control | 184 | 78.26 | 17.39 | 11.41 | 5.43 |
| 2025-01-06 00:00:00 | smart_feed_free_delivery | 204 | 81.86 | 18.63 | 14.71 | 2.45 |
| 2025-01-13 00:00:00 | control | 199 | 81.41 | 16.58 | 9.55 | 3.52 |
| 2025-01-13 00:00:00 | smart_feed_free_delivery | 170 | 82.94 | 17.06 | 14.12 | 2.94 |
| 2025-01-20 00:00:00 | control | 215 | 80.0 | 18.6 | 10.7 | 5.12 |
| 2025-01-20 00:00:00 | smart_feed_free_delivery | 196 | 80.61 | 17.86 | 15.82 | 4.59 |
| 2025-01-27 00:00:00 | control | 190 | 87.37 | 12.63 | 8.42 | 4.74 |
| 2025-01-27 00:00:00 | smart_feed_free_delivery | 200 | 81.5 | 18.5 | 17.5 | 3.5 |

## 5. Channel Unit Economics
| acquisition_channel | users | retained_d30 | first_order_d7 | gmv_30d | contribution_margin_30d | spend | clicks | installs | cac | margin_payback_30d |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| organic | 1480 | 6.01 | 70.47 | 2637.98 | 569.69 | 0.0 | 10716 | 1623 | 0.0 | nan |
| referral | 812 | 5.05 | 69.95 | 2639.46 | 562.86 | 239144.87 | 5719 | 892 | 294.51 | 1.91 |
| affiliate | 741 | 4.59 | 68.69 | 2154.39 | 451.64 | 458747.53 | 5287 | 815 | 619.09 | 0.73 |
| influencer | 578 | 2.94 | 65.92 | 1942.85 | 409.73 | 544574.63 | 4104 | 634 | 942.17 | 0.43 |
| google_ads | 1389 | 3.24 | 62.63 | 1932.25 | 399.69 | 1193754.03 | 10008 | 1528 | 859.43 | 0.47 |

## 6. Product Decision
- Recommendation: **Do not roll out the current treatment.**
- Rationale: The bundle improves early conversion, but the 30-day contribution margin is structurally worse.
- Next step: Split the bundle into two follow-up tests: one for the smart feed itself and one for the free-delivery incentive, so you can isolate where value is created and where promo burn destroys payback.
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
