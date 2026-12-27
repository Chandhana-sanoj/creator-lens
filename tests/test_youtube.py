from backend.app.tools.youtube_client import (
    search_channels,
    get_channel_details,
    get_latest_upload_date
)

from backend.app.services.creator_filter import (
    filter_by_subscribers,
    filter_by_recent_upload
)
def main():
    print("CREATORLENS - CREATOR DISCOVERY TEST\n")

    try:
        # Step 1: Search channels
        channels = search_channels(
            query="Malayalam skincare",
            max_results=5
        )

        if not channels:
            print("No channels found.")
            return

        # Step 2: Get channel IDs
        channel_ids = [
            channel["channel_id"]
            for channel in channels
        ]

        # Step 3: Retrieve official channel details
        details = get_channel_details(channel_ids)

        # Step 4: Apply subscriber eligibility filter
        eligible_channels = filter_by_subscribers(
            channels=details,
            min_subscribers=1000,
            max_subscribers=50000
        )

        print(f"Channels discovered: {len(details)}")
        print(f"Subscriber eligible: {len(eligible_channels)}")

        if not eligible_channels:
            print("No subscriber-eligible channels found.")
            return

        # Step 5: Retrieve latest upload dates
        for channel in eligible_channels:
            playlist_id = channel.get("uploads_playlist_id")

            channel["latest_upload_date"] = (
                get_latest_upload_date(playlist_id)
                if playlist_id
                else None
            )

        # Step 6: Apply recent upload filter
        active_channels = filter_by_recent_upload(
            channels=eligible_channels,
            days=90
        )

        print(f"Recently active (90 days): {len(active_channels)}\n")

        # Step 7: Display final eligible creators
        if not active_channels:
            print("No recently active eligible creators found.")
            return

        print("ELIGIBLE CREATORS:\n")

        for index, channel in enumerate(active_channels, start=1):
            print(f"{index}. {channel['title']}")
            print(f"   Subscribers: {channel['subscriber_count']}")
            print(f"   Latest upload: {channel['latest_upload_date']}")
            print(f"   Channel ID: {channel['channel_id']}")
            print()

    except (ValueError, RuntimeError) as error:
        print(f"Error: {error}")


if __name__ == "__main__":
    main()