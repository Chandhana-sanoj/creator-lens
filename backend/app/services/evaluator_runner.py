
import argparse
import json
from pathlib import Path

from backend.app.tools.groq_client import (
    get_groq_client,
    get_groq_model,
)
from backend.app.services.evaluation_guardrails import (
    model_input,
    validate_model_result,
)


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "evaluation"
    / "creator_relevance_seed.json"
)

RESULTS_DIR = (
    PROJECT_ROOT
    / "data"
    / "evaluation"
    / "results"
)


CAMPAIGN_DESCRIPTIONS = {
    "womens_footwear": (
        "Footwear, including shoes, sandals, heels, flats "
        "and other footwear."
    ),
    "mens_tshirts": "T-shirts and related T-shirt products.",
    "sunscreen": "Sunscreen and sun-protection products.",
}


SYSTEM_PROMPT = """
You are a synthetic creator relevance evaluator.

Your task is to classify a creator's content for a product-category
campaign using ONLY the supplied description and video titles.

IMPORTANT LABEL RULES:

1. relevant:
   The creator demonstrably covers the campaign's product category.

2. not_relevant:
   The supplied information clearly shows that the creator does not
   cover the campaign's product category.

3. uncertain:
   The available information is insufficient to determine whether
   the creator covers the product category.

The relevance label measures PRODUCT CATEGORY RELEVANCE ONLY.

Do not use target gender, intended audience, seller status, popularity,
or perceived brand suitability to decide relevance.

For example, a creator covering men's footwear is relevant to a
footwear campaign even if the campaign targets women.

A fashion or lifestyle creator is not automatically relevant to
every fashion or beauty product. Look for evidence about the actual
product category.

uncertain label:
Lifestyle, travel, daily routine or shopping content where the
product could plausibly appear but is not shown.

not_relevant:
Content focused on an unrelated subject, such as technology or
cooking, with no sign of the campaign product category.

For sunscreen:
- Direct sunscreen and sun-protection content is relevant.
- Outdoor travel content alone is not direct sunscreen evidence.
  It may be adjacent lifestyle content, so use uncertain when
  there is no direct product-category evidence.
- Unrelated content is not_relevant.

CREATOR TYPE:

Classify separately:
- individual: evidence indicates a personal creator.
- business: evidence indicates a store, company, clinic, retailer,
  manufacturer or other business.
- uncertain: the supplied information does not establish the type.

Do not guess creator type from a channel name.

individual:
Content centred on one person, including clear first-person
personal-creator wording such as "my" or "I".

business:
A shop, brand or clinic, or a person mainly promoting their
own store.

uncertain type:
No clear sign of either an individual creator or a business.
Do not infer ownership from a personal-sounding channel name.
If a person sells their own products, creator_type is business,
even when the channel is personal.

EVIDENCE:

Return evidence as a list of exact video titles or phrases copied
from the supplied description.

Do not invent evidence.
Do not use information outside the supplied input.
If evidence is insufficient, return an empty list.

Return only a JSON object with exactly these fields:

{
  "label": "relevant | not_relevant | uncertain",
  "evidence": [],
  "creator_type": "individual | business | uncertain"
}
"""


def load_records(split):
    with DATA_PATH.open("r", encoding="utf-8") as file:
        records = json.load(file)

    selected_records = [
        record
        for record in records
        if record.get("evaluation_split") == split
    ]

    if len(selected_records) != 20:
        raise ValueError(
            f"Expected 20 {split} records, "
            f"found {len(selected_records)}."
        )

    return selected_records


def evaluate_case(client, model, case):
    campaign_key = case["campaign"]

    if campaign_key not in CAMPAIGN_DESCRIPTIONS:
        raise ValueError(f"Unknown campaign: {campaign_key}")

    campaign_brief = CAMPAIGN_DESCRIPTIONS[campaign_key]

    safe_input = model_input(
        case=case,
        brief=campaign_brief,
    )

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT,
            },
            {
                "role": "user",
                "content": json.dumps(
                    safe_input,
                    ensure_ascii=False,
                ),
            },
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )

    content = response.choices[0].message.content

    if not content:
        raise ValueError("Groq returned an empty response.")

    result = json.loads(content)

    return validate_model_result(
        result=result,
        data=safe_input,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Run the synthetic CreatorLens evaluator."
    )

    parser.add_argument(
        "split",
        choices=["development", "held_out"],
        nargs="?",
        default="development",
        help="Evaluation split to run (default: development).",
    )

    args = parser.parse_args()
    split = args.split

    records = load_records(split)

    results_path = (
        RESULTS_DIR / f"{split}_results.json"
    )

    # Protect the held-out evaluation from accidental overwriting.
    if split == "held_out" and results_path.exists():
        raise SystemExit(
            f"Held-out results already exist: {results_path}"
        )

    client = get_groq_client()
    model = get_groq_model()

    print(f"Model: {model}")
    print(f"Evaluation split: {split}")
    print(f"Records: {len(records)}")
    print("Starting synthetic evaluation...\n")

    results = []

    for index, case in enumerate(records, start=1):
        creator_id = case["creator_id"]

        try:
            prediction = evaluate_case(
                client=client,
                model=model,
                case=case,
            )

            results.append({
                "creator_id": creator_id,
                "campaign": case["campaign"],
                "ground_truth": case["ground_truth"],
                "prediction": prediction,
                "status": "success",
            })

            print(
                f"[{index}/{len(records)}] {creator_id}: "
                f"{prediction['label']} | "
                f"{prediction['creator_type']} | "
                f"Evidence: {prediction['evidence_check']}"
            )

        except Exception as error:
            results.append({
                "creator_id": creator_id,
                "campaign": case["campaign"],
                "ground_truth": case["ground_truth"],
                "status": "error",
                "error": str(error),
            })

            print(
                f"[{index}/{len(records)}] "
                f"{creator_id}: ERROR - {error}"
            )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    output = {
        "model": model,
        "split": split,
        "total_records": len(records),
        "successful": sum(
            result["status"] == "success"
            for result in results
        ),
        "failed": sum(
            result["status"] == "error"
            for result in results
        ),
        "results": results,
    }

    with results_path.open("w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            indent=2,
            ensure_ascii=False,
        )
        file.write("\n")

    print("\nEvaluation completed.")
    print(f"Successful: {output['successful']}")
    print(f"Failed: {output['failed']}")
    print(f"Results saved to: {results_path}")


if __name__ == "__main__":
    main()
