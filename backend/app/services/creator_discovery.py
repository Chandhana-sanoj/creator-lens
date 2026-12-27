
from backend.app.tools.youtube_client import (
    search_channels,
    get_channel_details,
    get_latest_upload_date
)

from backend.app.services.creator_filter import (
    filter_by_subscribers,
    filter_by_recent_upload
)

from backend.app.services.keyword_planner import next_keyword

def search_and_filter_once(
    keyword: str,
    existing_creators: dict,
    min_subscribers: int,
    max_subscribers: int,
    activity_days: int
):
    """Perform one YouTube search and return newly eligible creators."""

    channels = search_channels(
        query=keyword,
        max_results=50
    )

    unique_channels = {
        channel["channel_id"]: channel
        for channel in channels
        if channel.get("channel_id")
    }

    search_record = {
        "keyword": keyword,
        "found": len(unique_channels),
        "eligible": 0
    }

    if not unique_channels:
        return {}, search_record

    details = get_channel_details(list(unique_channels.keys()))

    new_channels = [
        channel for channel in details
        if channel.get("channel_id") not in existing_creators
    ]

    subscriber_eligible = filter_by_subscribers(
        channels=new_channels,
        min_subscribers=min_subscribers,
        max_subscribers=max_subscribers
    )

    for channel in subscriber_eligible:
        playlist_id = channel.get("uploads_playlist_id")
        channel["latest_upload_date"] = (
            get_latest_upload_date(playlist_id)
            if playlist_id else None
        )

    active_channels = filter_by_recent_upload(
        channels=subscriber_eligible,
        days=activity_days
    )

    new_creators = {}

    for channel in active_channels:
        channel_id = channel["channel_id"]

        if channel_id in existing_creators:
            continue

        new_creators[channel_id] = channel
        search_record["eligible"] += 1

    return new_creators, search_record


def discover_creators(
    target_creators: int = 10,
    min_subscribers: int = 1000,
    max_subscribers: int = 50000,
    activity_days: int = 90,
    max_searches: int = 3,
    planner=next_keyword
):
    if target_creators <= 0:
        raise ValueError("Target creators must be greater than zero")

    if max_searches <= 0:
        raise ValueError("Maximum searches must be greater than zero")

    discovered_creators = {}
    attempted_keywords = []
    search_history = []
    planner_history = []

    stop_reason = "Maximum search budget exhausted"
    api_error = None

    while len(discovered_creators) < target_creators:

        # Enforce the actual YouTube search budget.
        if len(attempted_keywords) >= max_searches:
            stop_reason = "Maximum search budget exhausted"
            break

        # Ask the planner for one keyword.
        keyword = planner(planner_history)

        if (
            keyword is None
            or not isinstance(keyword, str)
            or not keyword.strip()
        ):
            stop_reason = "No search keyword available"
            break

        keyword = keyword.strip()
        attempted = {
            item.lower()
            for item in attempted_keywords
        }

        # Reject a repeated keyword before calling YouTube.
        if keyword.lower() in attempted:

            rejected_record = {
                "keyword": keyword,
                "found": 0,
                "eligible": 0,
                "status": "rejected_duplicate"
            }

            # Make the rejected suggestion visible to the planner.
            planner_history.append(rejected_record)

            # Use the deterministic fallback planner.
            keyword = next_keyword(planner_history)

            if (
                keyword is None
                or not isinstance(keyword, str)
                or not keyword.strip()
            ):
                stop_reason = "No unused fallback keywords available"
                break

            keyword = keyword.strip()

            # Never allow the fallback to repeat a search either.
            if keyword.lower() in attempted:
                stop_reason = "Fallback returned a repeated keyword"
                break

        attempted_keywords.append(keyword)

        print(f"\nSearching for: {keyword}")

        search_record = {
            "keyword": keyword,
            "found": 0,
            "eligible": 0
        }

        try:
            # Step 1: Search YouTube.
            channels = search_channels(
                query=keyword,
                max_results=50
            )

            if channels:

                # Step 2: Deduplicate results within this search.
                unique_channels = {
                    channel["channel_id"]: channel
                    for channel in channels
                    if channel.get("channel_id")
                }

                search_record["found"] = len(unique_channels)

                # Step 3: Retrieve official channel details.
                channel_ids = list(unique_channels.keys())

                details = get_channel_details(channel_ids)

                # Exclude creators already accepted in earlier searches.
                new_channels = [
                    channel
                    for channel in details
                    if channel.get("channel_id")
                    not in discovered_creators
                ]

                # Step 4: Apply subscriber eligibility.
                subscriber_eligible = filter_by_subscribers(
                    channels=new_channels,
                    min_subscribers=min_subscribers,
                    max_subscribers=max_subscribers
                )

                # Step 5: Retrieve latest upload dates.
                for channel in subscriber_eligible:
                    playlist_id = channel.get("uploads_playlist_id")

                    channel["latest_upload_date"] = (
                        get_latest_upload_date(playlist_id)
                        if playlist_id
                        else None
                    )

                # Step 6: Apply recent-upload eligibility.
                active_channels = filter_by_recent_upload(
                    channels=subscriber_eligible,
                    days=activity_days
                )

                # Step 7: Add only genuinely new eligible creators.
                for channel in active_channels:
                    channel_id = channel["channel_id"]

                    if channel_id in discovered_creators:
                        continue

                    discovered_creators[channel_id] = channel
                    search_record["eligible"] += 1

                    if len(discovered_creators) >= target_creators:
                        break

        except RuntimeError as error:
            # Preserve creators found before the API error.
            api_error = str(error)
            stop_reason = "api_error"
            break

        # Record only completed searches.
        search_history.append(search_record)
        planner_history.append(search_record.copy())

        print(
            f"Found: {search_record['found']} | "
            f"New eligible: {search_record['eligible']}"
        )

    # Target completion takes priority over other stop conditions.
    if len(discovered_creators) >= target_creators:
        stop_reason = "Target creator count reached"

    return {
        "creators": list(discovered_creators.values()),
        "attempted_keywords": attempted_keywords,
        "search_history": search_history,
        "planner_history": planner_history,
        "total_found": len(discovered_creators),
        "target_creators": target_creators,
        "searches_used": len(attempted_keywords),
        "stop_reason": stop_reason,
        "api_error": api_error
    }
