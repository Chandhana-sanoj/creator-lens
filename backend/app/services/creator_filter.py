
from datetime import datetime, timedelta, timezone
def filter_by_subscribers(
    channels: list[dict],
    min_subscribers: int,
    max_subscribers: int
) -> list[dict]:

    if min_subscribers < 0:
        raise ValueError("Minimum subscribers cannot be negative")

    if max_subscribers < min_subscribers:
        raise ValueError(
            "Maximum subscribers must be greater than or equal to minimum"
        )

    eligible_channels = []

    for channel in channels:
        subscriber_count = channel.get("subscriber_count")

        # Exclude channels with hidden or unavailable subscriber counts
        if subscriber_count is None:
            continue

        if channel.get("hidden_subscriber_count", False):
            continue

        try:
            subscriber_count = int(subscriber_count)
        except (ValueError, TypeError):
            continue

        if min_subscribers <= subscriber_count <= max_subscribers:
            eligible_channels.append(channel)

    return eligible_channels
def filter_by_recent_upload(
    channels: list[dict],
    days: int = 90
) -> list[dict]:

    if days <= 0:
        raise ValueError("Activity window must be greater than zero")

    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days)

    eligible_channels = []

    for channel in channels:
        upload_date = channel.get("latest_upload_date")

        if not upload_date:
            continue

        try:
            parsed_date = datetime.fromisoformat(
                upload_date.replace("Z", "+00:00")
            )

            if parsed_date.tzinfo is None:
                continue

            if parsed_date >= cutoff_date:
                eligible_channels.append(channel)

        except (ValueError, TypeError):
            continue

    return eligible_channels