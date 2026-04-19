from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.synthetic_data import CONTROL_VARIANT, PRIMARY_EXPERIMENT, TREATMENT_VARIANT


DATE_COLUMNS = {
    "users": ["registration_date"],
    "experiment_assignments": ["assigned_at"],
    "orders": ["order_date"],
    "deliveries": ["delivery_date"],
    "payments": ["payment_date"],
    "promotions": ["promo_date"],
    "events": ["event_date"],
    "marketing_spend": ["spend_date"],
}


def load_data(data_dir: str | Path) -> dict[str, pd.DataFrame]:
    data_path = Path(data_dir)
    dataset = {}
    for name, columns in DATE_COLUMNS.items():
        dataset[name] = pd.read_csv(data_path / f"{name}.csv", parse_dates=columns)
    return dataset


def enrich_orders(dataset: dict[str, pd.DataFrame]) -> pd.DataFrame:
    promotions = (
        dataset["promotions"]
        .groupby("order_id", as_index=False)
        .agg(discount_amount=("discount_amount", "sum"))
    )
    orders = (
        dataset["orders"]
        .merge(dataset["deliveries"], on="order_id", how="left")
        .merge(promotions, on="order_id", how="left")
        .merge(dataset["payments"][["order_id", "amount", "payment_status"]], on="order_id", how="left")
    )
    orders["discount_amount"] = orders["discount_amount"].fillna(0.0)
    orders["contribution_margin"] = (
        orders["merchant_commission_amount"]
        + orders["service_fee"]
        + orders["delivery_fee"]
        - orders["courier_cost"]
        - orders["discount_amount"]
    )
    return orders


def build_user_growth_mart(dataset: dict[str, pd.DataFrame]) -> pd.DataFrame:
    users = dataset["users"].copy()
    assignments = dataset["experiment_assignments"].copy()
    assignments = assignments[assignments["experiment_name"] == PRIMARY_EXPERIMENT]

    app_open_days = dataset["events"].copy()
    app_open_days = app_open_days[app_open_days["event_type"] == "app_open"]
    app_open_days = app_open_days.merge(
        users[["user_id", "registration_date"]],
        on="user_id",
        how="left",
    )
    app_open_days["day_since_registration"] = (
        app_open_days["event_date"].dt.normalize() - app_open_days["registration_date"].dt.normalize()
    ).dt.days
    app_open_days = app_open_days[app_open_days["day_since_registration"] >= 0]

    user_app_activity = (
        app_open_days.groupby("user_id")
        .agg(
            sessions_30d=("day_since_registration", lambda values: int(((values >= 0) & (values <= 30)).sum())),
            retained_d1=("day_since_registration", lambda values: int((values == 1).any())),
            retained_d7=("day_since_registration", lambda values: int((values == 7).any())),
            retained_d14=("day_since_registration", lambda values: int((values == 14).any())),
            retained_d30=("day_since_registration", lambda values: int((values == 30).any())),
        )
        .reset_index()
    )

    orders = enrich_orders(dataset).merge(
        users[["user_id", "registration_date"]],
        on="user_id",
        how="left",
    )
    orders["day_since_registration"] = (
        orders["order_date"].dt.normalize() - orders["registration_date"].dt.normalize()
    ).dt.days
    orders = orders[orders["day_since_registration"] >= 0]
    orders["is_successful"] = (orders["status"] != "cancelled").astype(int)
    orders["is_cancelled"] = (orders["status"] == "cancelled").astype(int)

    successful_orders = orders[orders["is_successful"] == 1].copy()
    first_order = (
        successful_orders.groupby("user_id", as_index=False)
        .agg(first_successful_order_day=("day_since_registration", "min"))
    )
    first_order["first_order_d7"] = (first_order["first_successful_order_day"] <= 7).astype(int)

    orders_30d = orders[orders["day_since_registration"] <= 30].copy()
    user_orders = (
        orders_30d.groupby("user_id")
        .agg(
            attempted_orders_30d=("order_id", "nunique"),
            cancelled_orders_30d=("is_cancelled", "sum"),
            successful_orders_30d=("is_successful", "sum"),
            gmv_30d=("order_amount", lambda values: float(values.sum())),
            discount_30d=("discount_amount", lambda values: float(values.sum())),
            contribution_margin_30d=("contribution_margin", lambda values: float(values.sum())),
            average_delivery_minutes_30d=("delivery_time_minutes", "mean"),
            late_delivery_share_30d=("is_late", "mean"),
        )
        .reset_index()
    )

    mart = (
        users.merge(assignments[["user_id", "variant"]], on="user_id", how="left")
        .merge(user_app_activity, on="user_id", how="left")
        .merge(first_order[["user_id", "first_order_d7"]], on="user_id", how="left")
        .merge(user_orders, on="user_id", how="left")
    )

    fill_zero_columns = [
        "sessions_30d",
        "retained_d1",
        "retained_d7",
        "retained_d14",
        "retained_d30",
        "first_order_d7",
        "attempted_orders_30d",
        "cancelled_orders_30d",
        "successful_orders_30d",
        "gmv_30d",
        "discount_30d",
        "contribution_margin_30d",
    ]
    for column in fill_zero_columns:
        mart[column] = mart[column].fillna(0)

    mart["average_delivery_minutes_30d"] = mart["average_delivery_minutes_30d"].fillna(0)
    mart["late_delivery_share_30d"] = mart["late_delivery_share_30d"].fillna(0)
    mart["cancel_rate_30d"] = np.where(
        mart["attempted_orders_30d"] > 0,
        mart["cancelled_orders_30d"] / mart["attempted_orders_30d"],
        0.0,
    )
    mart["cohort_week"] = mart["registration_date"].dt.normalize() - pd.to_timedelta(
        mart["registration_date"].dt.weekday,
        unit="D",
    )
    return mart


def build_retention_cohorts(user_growth_mart: pd.DataFrame) -> pd.DataFrame:
    metrics = {
        "retained_d1": "retention_d1_pct",
        "retained_d7": "retention_d7_pct",
        "retained_d14": "retention_d14_pct",
        "retained_d30": "retention_d30_pct",
    }

    cohort = (
        user_growth_mart.groupby(["cohort_week", "variant"], as_index=False)
        .agg(
            users=("user_id", "nunique"),
            retained_d1=("retained_d1", "mean"),
            retained_d7=("retained_d7", "mean"),
            retained_d14=("retained_d14", "mean"),
            retained_d30=("retained_d30", "mean"),
        )
    )

    for source, target in metrics.items():
        cohort[target] = (cohort[source] * 100).round(2)

    return cohort[
        [
            "cohort_week",
            "variant",
            "users",
            "retention_d1_pct",
            "retention_d7_pct",
            "retention_d14_pct",
            "retention_d30_pct",
        ]
    ]


def build_experiment_readout(user_growth_mart: pd.DataFrame) -> pd.DataFrame:
    readout = (
        user_growth_mart[user_growth_mart["variant"].isin([CONTROL_VARIANT, TREATMENT_VARIANT])]
        .groupby("variant", as_index=False)
        .agg(
            users=("user_id", "nunique"),
            first_order_d7=("first_order_d7", "mean"),
            retained_d30=("retained_d30", "mean"),
            successful_orders_30d=("successful_orders_30d", "mean"),
            gmv_30d=("gmv_30d", "mean"),
            discount_30d=("discount_30d", "mean"),
            contribution_margin_30d=("contribution_margin_30d", "mean"),
            cancel_rate_30d=("cancel_rate_30d", "mean"),
            late_delivery_share_30d=("late_delivery_share_30d", "mean"),
        )
    )

    pct_columns = ["first_order_d7", "retained_d30", "cancel_rate_30d", "late_delivery_share_30d"]
    for column in pct_columns:
        readout[column] = (readout[column] * 100).round(2)

    numeric_columns = ["successful_orders_30d", "gmv_30d", "discount_30d", "contribution_margin_30d"]
    for column in numeric_columns:
        readout[column] = readout[column].round(2)

    return readout


def build_channel_unit_economics(
    dataset: dict[str, pd.DataFrame],
    user_growth_mart: pd.DataFrame,
) -> pd.DataFrame:
    spend = (
        dataset["marketing_spend"]
        .groupby("acquisition_channel", as_index=False)
        .agg(
            spend=("spend_amount", "sum"),
            clicks=("clicks", "sum"),
            installs=("installs", "sum"),
        )
    )
    economics = (
        user_growth_mart.groupby("acquisition_channel", as_index=False)
        .agg(
            users=("user_id", "nunique"),
            retained_d30=("retained_d30", "mean"),
            first_order_d7=("first_order_d7", "mean"),
            gmv_30d=("gmv_30d", "mean"),
            contribution_margin_30d=("contribution_margin_30d", "mean"),
        )
        .merge(spend, on="acquisition_channel", how="left")
    )
    economics["spend"] = economics["spend"].fillna(0.0)
    economics["cac"] = np.where(economics["users"] > 0, economics["spend"] / economics["users"], 0.0)
    economics["margin_payback_30d"] = np.where(
        economics["cac"] > 0,
        economics["contribution_margin_30d"] / economics["cac"],
        np.nan,
    )
    economics["retained_d30"] = (economics["retained_d30"] * 100).round(2)
    economics["first_order_d7"] = (economics["first_order_d7"] * 100).round(2)
    for column in ["gmv_30d", "contribution_margin_30d", "spend", "cac", "margin_payback_30d"]:
        economics[column] = economics[column].round(2)
    return economics.sort_values("contribution_margin_30d", ascending=False)

