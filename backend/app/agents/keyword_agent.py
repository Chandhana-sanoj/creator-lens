from backend.app.tools.groq_client import (
    get_groq_client,
    get_groq_model
)

from backend.app.services.keyword_planner import next_keyword


def suggest_keyword(
    niche: str,
    language: str,
    region: str | None,
    candidates: list[str],
    history: list[dict]
) -> str | None:
    """
    Use Groq to select the most useful next search keyword.
    Fall back to deterministic planning if the LLM fails.
    """

    fallback = next_keyword(history, candidates)

    if not fallback:
        return None

    attempted = {
        item["keyword"].strip().lower()
        for item in history
    }

    available = [
        keyword for keyword in candidates
        if keyword.strip().lower() not in attempted
    ]

    if not available:
        return None

    try:
        client = get_groq_client()

        response = client.chat.completions.create(
            model=get_groq_model(),
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a YouTube creator discovery planner. "
                        "Choose exactly one keyword from the available keywords. "
                        "Prefer a meaningfully different discovery angle from previous searches. "
                        "Avoid minor wording variations of previously attempted keywords. "
                        "Return only the exact keyword, with no explanation."
                    )
                },
                {
                    "role": "user",
                    "content": f"""
Campaign niche: {niche}
Language: {language}
Region: {region}

Previous search history:
{history}

Available keywords:
{available}

Choose the most useful next keyword.
"""
                }
            ],
            max_completion_tokens=256
        )

        suggestion = (
            response.choices[0].message.content or ""
        ).strip().strip('"').strip("'")

        if suggestion in available:
            return suggestion

    except Exception:
        pass

    return fallback