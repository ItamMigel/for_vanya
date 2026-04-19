from __future__ import annotations

import argparse

from src.synthetic_data import GeneratorConfig, generate_dataset, save_dataset


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic food delivery product data.")
    parser.add_argument("--num-users", type=int, default=40_000, help="Number of users to simulate.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility.")
    parser.add_argument("--output-dir", default="data", help="Directory for generated CSV files.")
    parser.add_argument("--registration-start", default="2025-01-01", help="Registration start date.")
    parser.add_argument("--registration-end", default="2025-03-31", help="Registration end date.")
    parser.add_argument("--observation-end", default="2025-05-31", help="Final date of observed behavior.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config = GeneratorConfig(
        num_users=args.num_users,
        seed=args.seed,
        registration_start=args.registration_start,
        registration_end=args.registration_end,
        observation_end=args.observation_end,
    )
    dataset = generate_dataset(config)
    save_dataset(dataset, args.output_dir)

    users = dataset["users"]
    orders = dataset["orders"]
    deliveries = dataset["deliveries"]
    assignments = dataset["experiment_assignments"]
    cancellations = (deliveries["status"] == "cancelled").mean() * 100 if len(deliveries) else 0

    print("Synthetic product data generated successfully.")
    print(f"Users: {len(users):,}")
    print(f"Orders: {len(orders):,}")
    print(f"Experiment assignments: {len(assignments):,}")
    print(f"Cancellation rate: {cancellations:.2f}%")
    print(f"Output directory: {args.output_dir}")


if __name__ == "__main__":
    main()

