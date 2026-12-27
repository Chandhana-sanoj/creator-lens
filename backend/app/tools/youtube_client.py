
import os
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from dotenv import load_dotenv

load_dotenv()

YOUTUBE_API_URL = "https://www.googleapis.com/youtube/v3/search"


def search_channels(query: str, max_results: int = 5):
    api_key = os.getenv("YOUTUBE_API_KEY")

    if not api_key:
        raise ValueError("YOUTUBE_API_KEY is missing from the .env file")

    if not 1 <= max_results <= 50:
        raise ValueError("max_results must be between 1 and 50")

    params = {
        "part": "snippet",
        "type": "channel",
        "q": query,
        "maxResults": max_results,
        "key": api_key
    }

    url = f"{YOUTUBE_API_URL}?{urlencode(params)}"
    request = Request(url)

    try:
        with urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        channels = []

        for item in data.get("items", []):
            channels.append({
                "channel_id": item["id"]["channelId"],
                "title": item["snippet"]["title"],
                "description": item["snippet"]["description"]
            })

        return channels

    except HTTPError as error:
        raise RuntimeError(
            f"YouTube API returned HTTP {error.code}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            "Could not connect to YouTube API"
        ) from error

CHANNELS_API_URL = "https://www.googleapis.com/youtube/v3/channels"


def get_channel_details(channel_ids: list[str]):
    api_key = os.getenv("YOUTUBE_API_KEY")

    if not api_key:
        raise ValueError("YOUTUBE_API_KEY is missing")

    if not channel_ids:
        return []

    if len(channel_ids) > 50:
        raise ValueError("Maximum 50 channel IDs per request")

    params = {
        "part": "snippet,statistics,contentDetails",
        "id": ",".join(channel_ids),
        "key": api_key
    }

    url = f"{CHANNELS_API_URL}?{urlencode(params)}"
    request = Request(url)

    try:
        with urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode("utf-8"))

        channels = []

        for item in data.get("items", []):
            statistics = item.get("statistics", {})

            channels.append({
                "channel_id": item["id"],
                "title": item["snippet"]["title"],
                "subscriber_count": statistics.get("subscriberCount"),
                "view_count": statistics.get("viewCount"),
                "video_count": statistics.get("videoCount"),
                "hidden_subscriber_count": statistics.get(
                    "hiddenSubscriberCount", False
                ),
                "uploads_playlist_id": item["contentDetails"]["relatedPlaylists"]["uploads"]
            })

        return channels

    except HTTPError as error:
        raise RuntimeError(
            f"YouTube API returned HTTP {error.code}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            "Could not connect to YouTube API"
        ) from error

def get_latest_upload_date(playlist_id: str):
    api_key = os.getenv("YOUTUBE_API_KEY")

    if not api_key:
        raise ValueError("YOUTUBE_API_KEY is missing")

    params = {
        "part": "contentDetails",
        "playlistId": playlist_id,
        "maxResults": 5,
        "key": api_key
    }

    url = f"https://www.googleapis.com/youtube/v3/playlistItems?{urlencode(params)}"
    request = Request(url)

    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))

        dates = [
            item.get("contentDetails", {}).get("videoPublishedAt")
            for item in data.get("items", [])
        ]

        valid_dates = [date for date in dates if date]

        return max(valid_dates, default=None)

    except HTTPError as error:
        if error.code == 404:
            return None

        raise RuntimeError(
            f"YouTube API returned HTTP {error.code}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            "Could not connect to YouTube API"
        ) from error