
from typing import Any


VALID_LABELS = {
    "relevant",
    "not_relevant",
    "uncertain",
}

VALID_CREATOR_TYPES = {
    "individual",
    "business",
    "uncertain",
}


def model_input(case: dict, brief: str) -> dict:
    """
    Build the only information that may be sent to the evaluator model.

    Deliberately excludes:
    - creator_id
    - profile.name
    - ground_truth
    - evaluation notes
    """

    return {
        "campaign": brief,
        "description": case["profile"].get("description", ""),
        "video_titles": case.get("video_titles", []),
    }


def check_evidence(result: dict, data: dict) -> dict:
    """
    Validate that every evidence item exists in the supplied description
    or matches one of the supplied video titles.

    Unsupported or missing evidence changes the relevance label to
    'uncertain'.
    """

    result = result.copy()

    description = data.get("description", "").lower()

    titles = [
        title.lower()
        for title in data.get("video_titles", [])
        if isinstance(title, str)
    ]

    evidence = result.get("evidence", [])

    if not isinstance(evidence, list):
        valid = False
    else:
        valid = all(
            isinstance(item, str)
            and item.strip()
            and (
                item.lower() in titles
                or item.lower() in description
            )
            for item in evidence
        )

    if not valid or (
        result.get("label") == "relevant"
        and not evidence
    ):
        result["label"] = "uncertain"
        result["evidence_check"] = "failed"
    else:
        result["evidence_check"] = "passed"

    return result


def validate_model_result(result: dict, data: dict) -> dict:
    """
    Validate the model's output structure and allowed classification values.
    Then validate its evidence.
    """

    if not isinstance(result, dict):
        raise ValueError("Model output must be a JSON object.")

    label = result.get("label")
    creator_type = result.get("creator_type")

    if label not in VALID_LABELS:
        raise ValueError(f"Invalid relevance label: {label}")

    if creator_type not in VALID_CREATOR_TYPES:
        raise ValueError(f"Invalid creator type: {creator_type}")

    evidence = result.get("evidence")

    if not isinstance(evidence, list):
        raise ValueError("Model evidence must be a list.")

    return check_evidence(result, data)
