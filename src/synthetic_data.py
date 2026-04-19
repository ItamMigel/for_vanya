from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


PRIMARY_EXPERIMENT = "onboarding_bundle_v1"
CONTROL_VARIANT = "control"
TREATMENT_VARIANT = "smart_feed_free_delivery"

CITIES = {
    "Moscow": {"weight": 0.34, "delivery_fee": 169, "courier_cost": 128, "eta": 34},
    "Saint Petersburg": {"weight": 0.23, "delivery_fee": 159, "courier_cost": 118, "eta": 36},
    "Kazan": {"weight": 0.14, "delivery_fee": 149, "courier_cost": 111, "eta": 32},
    "Yekaterinburg": {"weight": 0.14, "delivery_fee": 149, "courier_cost": 109, "eta": 33},
    "Novosibirsk": {"weight": 0.15, "delivery_fee": 155, "courier_cost": 114, "eta": 35},
}

CHANNELS = {
    "organic": 0.30,
    "google_ads": 0.28,
    "referral": 0.16,
    "influencer": 0.11,
    "affiliate": 0.15,
}

CHANNEL_CAC = {
    "organic": 0.0,
    "google_ads": 840.0,
    "referral": 290.0,
    "influencer": 930.0,
    "affiliate": 610.0,
}

DEVICE_WEIGHTS = {"android": 0.62, "ios": 0.38}
GENDER_WEIGHTS = {"male": 0.46, "female": 0.52, "other": 0.02}
PAYMENT_METHODS = {"card": 0.74, "sbp": 0.21, "apple_pay": 0.05}

MENU_ITEMS = [
    ("Pizza Margherita", 340, 490),
    ("Poke Bowl", 390, 560),
    ("Tom Yum", 360, 520),
    ("Caesar Salad", 290, 430),
    ("Sushi Set", 520, 790),
    ("Ramen", 340, 470),
    ("Burger Combo", 380, 540),
    ("Iced Latte", 170, 260),
    ("Cheesecake", 220, 330),
    ("Pasta Alfredo", 320, 480),
    ("Chicken Wrap", 260, 390),
    ("Lemonade", 120, 190),
]

SEGMENTS = {
    "one_and_done": {
        "weight": 0.21,
        "session_base": 0.15,
        "order_base": 0.18,
        "decay": 6.5,
        "aov_multiplier": 0.86,
        "promo_sensitivity": 0.40,
    },
    "value_hunter": {
        "weight": 0.19,
        "session_base": 0.20,
        "order_base": 0.22,
        "decay": 11.0,
        "aov_multiplier": 0.92,
        "promo_sensitivity": 0.85,
    },
    "routine_regular": {
        "weight": 0.28,
        "session_base": 0.25,
        "order_base": 0.29,
        "decay": 16.0,
        "aov_multiplier": 1.02,
        "promo_sensitivity": 0.25,
    },
    "power_user": {
        "weight": 0.17,
        "session_base": 0.33,
        "order_base": 0.35,
        "decay": 24.0,
        "aov_multiplier": 1.18,
        "promo_sensitivity": 0.18,
    },
    "weekend_only": {
        "weight": 0.15,
        "session_base": 0.18,
        "order_base": 0.24,
        "decay": 15.0,
        "aov_multiplier": 0.98,
        "promo_sensitivity": 0.33,
    },
}


@dataclass(frozen=True)
class GeneratorConfig:
    num_users: int = 40_000
    seed: int = 42
    registration_start: str = "2025-01-01"
    registration_end: str = "2025-03-31"
    observation_end: str = "2025-05-31"


def weighted_choice(rng: np.random.Generator, weighted_items: dict[str, float]) -> str:
    keys = list(weighted_items.keys())
    weights = list(weighted_items.values())
    return str(rng.choice(keys, p=weights))


def segment_for_channel(rng: np.random.Generator, channel: str) -> str:
    adjustments = {
        "organic": {"routine_regular": 0.05, "power_user": 0.03},
        "referral": {"routine_regular": 0.04, "power_user": 0.04},
        "google_ads": {"one_and_done": 0.05, "value_hunter": 0.03},
        "influencer": {"one_and_done": 0.04, "value_hunter": 0.03},
        "affiliate": {"value_hunter": 0.04},
    }
    base = {segment: meta["weight"] for segment, meta in SEGMENTS.items()}
    for segment, delta in adjustments.get(channel, {}).items():
        base[segment] += delta

    total = sum(base.values())
    normalized = {segment: value / total for segment, value in base.items()}
    return weighted_choice(rng, normalized)


def session_probability(
    day_since_registration: int,
    segment: str,
    acquisition_channel: str,
    variant: str,
    last_negative_experience_day: int | None,
    days_since_last_order: int | None,
) -> float:
    meta = SEGMENTS[segment]
    base = meta["session_base"] * math.exp(-day_since_registration / meta["decay"])

    if day_since_registration == 0:
        base += 0.70
    elif day_since_registration <= 3:
        base += 0.10

    if acquisition_channel in {"organic", "referral"}:
        base += 0.02
    elif acquisition_channel in {"google_ads", "influencer"}:
        base -= 0.01

    if day_since_registration in {6, 7, 13, 14, 20, 21, 27, 28}:
        base += 0.05 if segment == "weekend_only" else 0.01

    if variant == TREATMENT_VARIANT and day_since_registration <= 14:
        base += 0.03

    if days_since_last_order is not None and days_since_last_order <= 5:
        base += 0.05

    if last_negative_experience_day is not None and day_since_registration - last_negative_experience_day <= 7:
        base -= 0.08

    return float(np.clip(base, 0.02, 0.95))


def order_probability(
    day_since_registration: int,
    segment: str,
    acquisition_channel: str,
    device: str,
    variant: str,
    days_since_last_order: int | None,
) -> float:
    meta = SEGMENTS[segment]
    base = meta["order_base"]

    if day_since_registration == 0:
        base += 0.25
    elif day_since_registration <= 7:
        base += 0.04

    if acquisition_channel in {"organic", "referral"}:
        base += 0.02
    if device == "ios":
        base += 0.015
    if days_since_last_order is not None and days_since_last_order <= 3:
        base -= 0.05

    if variant == TREATMENT_VARIANT and day_since_registration <= 14:
        base += 0.035

    return float(np.clip(base, 0.04, 0.85))


def build_order_items(
    rng: np.random.Generator,
    segment: str,
    order_id: int,
    order_item_id_start: int,
) -> tuple[list[tuple[int, int, str, int, float]], float, int]:
    item_rows: list[tuple[int, int, str, int, float]] = []
    basket_size = int(rng.choice([1, 2, 3, 4, 5], p=[0.18, 0.30, 0.27, 0.17, 0.08]))
    order_amount = 0.0
    next_order_item_id = order_item_id_start

    for _ in range(basket_size):
        item_name, low, high = MENU_ITEMS[int(rng.integers(0, len(MENU_ITEMS)))]
        quantity = int(rng.choice([1, 2, 3], p=[0.76, 0.20, 0.04]))
        unit_price = float(rng.integers(low, high + 1))
        unit_price *= SEGMENTS[segment]["aov_multiplier"]
        unit_price = round(unit_price, 2)
        order_amount += unit_price * quantity
        item_rows.append((next_order_item_id, order_id, item_name, quantity, unit_price))
        next_order_item_id += 1

    return item_rows, round(order_amount, 2), next_order_item_id


def generate_dataset(config: GeneratorConfig) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(config.seed)

    registration_start = pd.Timestamp(config.registration_start)
    registration_end = pd.Timestamp(config.registration_end)
    observation_end = pd.Timestamp(config.observation_end)

    users_rows = []
    experiment_rows = []
    orders_rows = []
    order_items_rows = []
    deliveries_rows = []
    payments_rows = []
    promotions_rows = []
    events_rows = []

    order_id = 1
    order_item_id = 1
    delivery_id = 1
    payment_id = 1
    promo_id = 1
    assignment_id = 1
    event_id = 1
    session_id = 1

    city_names = list(CITIES.keys())
    city_weights = [meta["weight"] for meta in CITIES.values()]

    date_span = (registration_end - registration_start).days + 1

    for user_id in range(1, config.num_users + 1):
        registration_date = registration_start + pd.Timedelta(days=int(rng.integers(0, date_span)))
        registration_ts = registration_date + pd.Timedelta(
            hours=int(rng.integers(8, 22)),
            minutes=int(rng.integers(0, 60)),
        )

        city = str(rng.choice(city_names, p=city_weights))
        acquisition_channel = weighted_choice(rng, CHANNELS)
        lifecycle_segment = segment_for_channel(rng, acquisition_channel)
        device = weighted_choice(rng, DEVICE_WEIGHTS)
        gender = weighted_choice(rng, GENDER_WEIGHTS)
        variant = CONTROL_VARIANT if rng.random() < 0.5 else TREATMENT_VARIANT

        users_rows.append(
            (
                user_id,
                registration_ts,
                city,
                int(rng.integers(18, 56)),
                gender,
                device,
                acquisition_channel,
                lifecycle_segment,
            )
        )
        experiment_rows.append((assignment_id, user_id, PRIMARY_EXPERIMENT, variant, registration_ts))
        assignment_id += 1

        events_rows.append((event_id, user_id, session_id, registration_ts, "registration"))
        event_id += 1
        session_id += 1

        days_observed = max(0, (observation_end - registration_date).days)
        last_negative_experience_day: int | None = None
        last_order_day: int | None = None
        successful_orders = 0

        for day in range(days_observed + 1):
            days_since_last_order = None if last_order_day is None else day - last_order_day
            if rng.random() > session_probability(
                day_since_registration=day,
                segment=lifecycle_segment,
                acquisition_channel=acquisition_channel,
                variant=variant,
                last_negative_experience_day=last_negative_experience_day,
                days_since_last_order=days_since_last_order,
            ):
                continue

            session_ts = registration_ts + pd.Timedelta(
                days=day,
                hours=int(rng.integers(9, 23)),
                minutes=int(rng.integers(0, 60)),
            )
            current_session_id = session_id
            session_id += 1

            session_events = ["app_open", "home_feed_view", "restaurant_list_view"]
            if rng.random() < 0.82:
                session_events.append("menu_view")
            if rng.random() < 0.54:
                session_events.append("add_to_cart")

            for index, event_type in enumerate(session_events):
                events_rows.append(
                    (
                        event_id,
                        user_id,
                        current_session_id,
                        session_ts + pd.Timedelta(seconds=35 * index),
                        event_type,
                    )
                )
                event_id += 1

            if rng.random() > order_probability(
                day_since_registration=day,
                segment=lifecycle_segment,
                acquisition_channel=acquisition_channel,
                device=device,
                variant=variant,
                days_since_last_order=days_since_last_order,
            ):
                continue

            item_rows, order_amount, order_item_id = build_order_items(
                rng=rng,
                segment=lifecycle_segment,
                order_id=order_id,
                order_item_id_start=order_item_id,
            )
            order_items_rows.extend(item_rows)

            status = str(rng.choice(["delivered", "delayed", "cancelled"], p=[0.88, 0.08, 0.04]))
            if last_negative_experience_day is not None and day - last_negative_experience_day <= 2:
                status = str(rng.choice(["delivered", "delayed", "cancelled"], p=[0.84, 0.11, 0.05]))

            city_meta = CITIES[city]
            promised_eta = int(city_meta["eta"] + rng.integers(-3, 4))
            if status == "delayed":
                delivery_time_minutes = int(promised_eta + rng.integers(8, 18))
            elif status == "cancelled":
                delivery_time_minutes = int(promised_eta + rng.integers(0, 4))
            else:
                delivery_time_minutes = int(max(16, promised_eta + rng.integers(-8, 7)))

            courier_cost = round(
                city_meta["courier_cost"] * float(rng.uniform(0.9, 1.16)),
                2,
            )
            service_fee = round(max(19.0, order_amount * 0.055), 2)
            delivery_fee = float(city_meta["delivery_fee"])
            merchant_commission = round(order_amount * float(rng.uniform(0.16, 0.21)), 2)

            discount_amount = 0.0
            promo_code = ""
            promo_type = ""

            if variant == TREATMENT_VARIANT and successful_orders < 2 and day <= 14:
                discount_amount = delivery_fee
                promo_code = "FREEDEL_START"
                promo_type = "delivery_subsidy"
            elif rng.random() < SEGMENTS[lifecycle_segment]["promo_sensitivity"] * 0.18:
                discount_amount = round(order_amount * float(rng.uniform(0.08, 0.16)), 2)
                promo_code = "SAVE_MORE"
                promo_type = "basket_discount"
            elif day >= 21 and days_since_last_order is not None and days_since_last_order >= 10 and rng.random() < 0.12:
                discount_amount = round(order_amount * 0.15, 2)
                promo_code = "WINBACK15"
                promo_type = "reactivation"

            charged_amount = round(order_amount + service_fee + delivery_fee - discount_amount, 2)
            if status == "cancelled":
                charged_amount = 0.0
                merchant_commission = 0.0
                service_fee = 0.0
                discount_amount = 0.0

            orders_rows.append(
                (
                    order_id,
                    user_id,
                    session_ts + pd.Timedelta(minutes=2),
                    city,
                    order_amount,
                    service_fee,
                    delivery_fee,
                    merchant_commission,
                )
            )
            deliveries_rows.append(
                (
                    delivery_id,
                    order_id,
                    session_ts + pd.Timedelta(minutes=delivery_time_minutes + 6),
                    promised_eta,
                    delivery_time_minutes,
                    courier_cost,
                    status,
                    int(status == "delayed" or delivery_time_minutes > promised_eta),
                )
            )
            payments_rows.append(
                (
                    payment_id,
                    order_id,
                    session_ts + pd.Timedelta(minutes=2, seconds=30),
                    charged_amount,
                    weighted_choice(rng, PAYMENT_METHODS),
                    "refunded" if status == "cancelled" else "captured",
                )
            )

            if promo_code:
                promotions_rows.append(
                    (
                        promo_id,
                        user_id,
                        order_id,
                        promo_code,
                        promo_type,
                        round(discount_amount, 2),
                        session_ts + pd.Timedelta(minutes=1, seconds=30),
                    )
                )
                promo_id += 1

            events_rows.append(
                (
                    event_id,
                    user_id,
                    current_session_id,
                    session_ts + pd.Timedelta(minutes=1, seconds=10),
                    "checkout_started",
                )
            )
            event_id += 1
            events_rows.append(
                (
                    event_id,
                    user_id,
                    current_session_id,
                    session_ts + pd.Timedelta(minutes=2),
                    "order_placed",
                )
            )
            event_id += 1

            if status != "cancelled":
                successful_orders += 1
                last_order_day = day
            else:
                last_negative_experience_day = day

            if status in {"delayed", "cancelled"}:
                last_negative_experience_day = day

            order_id += 1
            delivery_id += 1
            payment_id += 1

    users = pd.DataFrame(
        users_rows,
        columns=[
            "user_id",
            "registration_date",
            "city",
            "age",
            "gender",
            "device",
            "acquisition_channel",
            "lifecycle_segment",
        ],
    )
    experiment_assignments = pd.DataFrame(
        experiment_rows,
        columns=["assignment_id", "user_id", "experiment_name", "variant", "assigned_at"],
    )
    orders = pd.DataFrame(
        orders_rows,
        columns=[
            "order_id",
            "user_id",
            "order_date",
            "city",
            "order_amount",
            "service_fee",
            "delivery_fee",
            "merchant_commission_amount",
        ],
    )
    order_items = pd.DataFrame(
        order_items_rows,
        columns=["order_item_id", "order_id", "item_name", "quantity", "price"],
    )
    deliveries = pd.DataFrame(
        deliveries_rows,
        columns=[
            "delivery_id",
            "order_id",
            "delivery_date",
            "promised_eta_minutes",
            "delivery_time_minutes",
            "courier_cost",
            "status",
            "is_late",
        ],
    )
    payments = pd.DataFrame(
        payments_rows,
        columns=[
            "payment_id",
            "order_id",
            "payment_date",
            "amount",
            "payment_method",
            "payment_status",
        ],
    )
    promotions = pd.DataFrame(
        promotions_rows,
        columns=[
            "promo_id",
            "user_id",
            "order_id",
            "promo_code",
            "promo_type",
            "discount_amount",
            "promo_date",
        ],
    )
    events = pd.DataFrame(
        events_rows,
        columns=["event_id", "user_id", "session_id", "event_date", "event_type"],
    )

    acquired_users = (
        users.assign(registration_day=users["registration_date"].dt.normalize())
        .groupby(["registration_day", "acquisition_channel"], as_index=False)
        .agg(new_users=("user_id", "size"))
    )
    marketing_rows = []
    spend_id = 1
    for row in acquired_users.itertuples(index=False):
        installs = int(round(row.new_users * float(rng.uniform(1.02, 1.18))))
        clicks = int(round(max(installs / float(rng.uniform(0.10, 0.22)), row.new_users)))
        spend_amount = round(row.new_users * CHANNEL_CAC[row.acquisition_channel] * float(rng.uniform(0.94, 1.09)), 2)
        marketing_rows.append(
            (
                spend_id,
                row.registration_day,
                row.acquisition_channel,
                f"{row.acquisition_channel}_core",
                spend_amount,
                clicks,
                installs,
            )
        )
        spend_id += 1

    marketing_spend = pd.DataFrame(
        marketing_rows,
        columns=[
            "spend_id",
            "spend_date",
            "acquisition_channel",
            "campaign_name",
            "spend_amount",
            "clicks",
            "installs",
        ],
    )

    return {
        "users": users,
        "experiment_assignments": experiment_assignments,
        "orders": orders,
        "order_items": order_items,
        "deliveries": deliveries,
        "payments": payments,
        "promotions": promotions,
        "events": events,
        "marketing_spend": marketing_spend,
    }


def save_dataset(dataset: dict[str, pd.DataFrame], output_dir: str | Path) -> None:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    for name, dataframe in dataset.items():
        dataframe.to_csv(output_path / f"{name}.csv", index=False)
