DEFAULT_KEYWORDS = [
    "Malayalam skincare",
    "Malayalam beauty",
    "Kerala lifestyle",
]


def generate_keywords(
    niche: str,
    language: str,
    region: str | None = None
) -> list[str]:
    """Generate deterministic search keywords from a campaign brief."""

    keywords = [
        f"{language} {niche} creators",
        f"{region} skincare creators",
        f"{language} sunscreen reviews",
        f"{language} skincare product reviews",
        f"{language} GRWM creators",
        f"{language} beauty routines",
        f"{language} lifestyle vloggers",
        f"{region} beauty influencers",
    ]

    if region:
        keywords.append(f"{region} {niche} creators")

    # Remove duplicates while preserving order.
    return list(dict.fromkeys(
        keyword.strip() for keyword in keywords if keyword.strip()
    ))


def next_keyword(history, candidates=None):
    """Return the next keyword that has not already been attempted."""

    if candidates is None:
        candidates = DEFAULT_KEYWORDS

    tried = {
        item["keyword"].strip().lower()
        for item in history
    }

    for keyword in candidates:
        if keyword.strip().lower() not in tried:
            return keyword

    return None