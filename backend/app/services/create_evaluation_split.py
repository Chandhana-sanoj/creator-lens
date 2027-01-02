
import itertools
import json
import random
from collections import Counter
from pathlib import Path


DATA_PATH = (
    Path(__file__).resolve().parents[3]
    / "data"
    / "evaluation"
    / "creator_relevance_seed.json"
)

SEED = 2027


def get_features(case):
    return {
        "label": case["ground_truth"]["label"],
        "creator_type": case["ground_truth"]["creator_type"],
        "hard_case": case["creator_id"].startswith("HARD"),
    }


def calculate_balance_score(records, selected_ids):
    """
    Measure how closely the selected half matches half of the
    records' distribution for labels, creator types and hard cases.
    """

    features = [get_features(r) for r in records]
    selected = [
        get_features(r)
        for r in records
        if r["creator_id"] in selected_ids
    ]

    score = 0

    for field in ("label", "creator_type", "hard_case"):
        total_counts = Counter(item[field] for item in features)
        selected_counts = Counter(item[field] for item in selected)

        for value, total in total_counts.items():
            expected = total / 2
            actual = selected_counts[value]
            score += (actual - expected) ** 2

    return score


def main():
    with DATA_PATH.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if len(records) != 40:
        raise ValueError(
            f"Expected 40 records, found {len(records)}."
        )

    ids = [r["creator_id"] for r in records]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate creator IDs found.")

    if any("evaluation_split" in r for r in records):
        raise ValueError(
            "Split already exists. Refusing to overwrite it."
        )

    rng = random.Random(SEED)

    development_ids = set()

    campaigns = sorted({r["campaign"] for r in records})

    for campaign in campaigns:
        campaign_records = [
            r for r in records if r["campaign"] == campaign
        ]

        half_size = len(campaign_records) // 2

        if len(campaign_records) % 2 != 0:
            raise ValueError(
                f"Campaign {campaign} has an odd number of records."
            )

        combinations = list(
            itertools.combinations(campaign_records, half_size)
        )

        rng.shuffle(combinations)

        best_combination = min(
            combinations,
            key=lambda combo: calculate_balance_score(
                campaign_records,
                {r["creator_id"] for r in combo},
            ),
        )

        development_ids.update(
            r["creator_id"] for r in best_combination
        )

    for record in records:
        record["evaluation_split"] = (
            "development"
            if record["creator_id"] in development_ids
            else "held_out"
        )

    with DATA_PATH.open("w", encoding="utf-8") as file:
        json.dump(records, file, indent=2, ensure_ascii=False)
        file.write("\n")

    print("Evaluation split saved.")
    print(f"Seed: {SEED}")

    for split in ("development", "held_out"):
        subset = [
            r for r in records
            if r["evaluation_split"] == split
        ]

        print(f"\n{split.upper()}: {len(subset)} records")

        print(
            "Campaigns:",
            dict(Counter(r["campaign"] for r in subset))
        )

        print(
            "Labels:",
            dict(Counter(
                r["ground_truth"]["label"] for r in subset
            ))
        )

        print(
            "Creator types:",
            dict(Counter(
                r["ground_truth"]["creator_type"] for r in subset
            ))
        )

        print(
            "Hard cases:",
            sum(r["creator_id"].startswith("HARD") for r in subset)
        )


if __name__ == "__main__":
    main()
