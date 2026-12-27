
from datetime import datetime, timezone

import backend.app.services.creator_discovery as discovery


def make_channel(channel_id):
    return {
        "channel_id": channel_id,
        "title": f"Creator {channel_id}",
        "subscriber_count": 10000,
        "hidden_subscriber_count": False,
        "uploads_playlist_id": f"playlist_{channel_id}"
    }


def setup_youtube_mocks(monkeypatch, search_results):
    """Mock YouTube API functions for offline tests."""

    monkeypatch.setattr(
        discovery,
        "search_channels",
        lambda query, max_results: search_results.get(query, [])
    )

    def fake_details(channel_ids):
        return [
            make_channel(channel_id)
            for channel_id in channel_ids
        ]

    monkeypatch.setattr(
        discovery,
        "get_channel_details",
        fake_details
    )

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        discovery,
        "get_latest_upload_date",
        lambda playlist_id: recent_date
    )


# --------------------------------------------------
# Original discovery tests
# --------------------------------------------------

def test_discovery_retries_and_deduplicates(monkeypatch):
    search_results = {
        "keyword one": [
            {"channel_id": "creator_1"}
        ],
        "keyword two": [
            {"channel_id": "creator_1"},
            {"channel_id": "creator_2"}
        ]
    }

    setup_youtube_mocks(monkeypatch, search_results)

    def fake_planner(history):
        keywords = ["keyword one", "keyword two"]

        if len(history) < len(keywords):
            return keywords[len(history)]

        return None

    result = discovery.discover_creators(
        target_creators=2,
        max_searches=3,
        planner=fake_planner
    )

    assert result["total_found"] == 2

    assert result["attempted_keywords"] == [
        "keyword one",
        "keyword two"
    ]

    assert result["search_history"][0]["eligible"] == 1
    assert result["search_history"][1]["eligible"] == 1

    assert len({
        creator["channel_id"]
        for creator in result["creators"]
    }) == 2

    assert result["stop_reason"] == "Target creator count reached"


def test_discovery_stops_at_search_budget(monkeypatch):
    setup_youtube_mocks(monkeypatch, {})

    def fake_planner(history):
        return f"keyword {len(history) + 1}"

    result = discovery.discover_creators(
        target_creators=10,
        max_searches=2,
        planner=fake_planner
    )

    assert result["total_found"] == 0
    assert result["searches_used"] == 2

    assert result["attempted_keywords"] == [
        "keyword 1",
        "keyword 2"
    ]

    assert result["stop_reason"] == "Maximum search budget exhausted"


def test_discovery_stops_when_target_reached(monkeypatch):
    search_results = {
        "first keyword": [
            {"channel_id": "creator_1"},
            {"channel_id": "creator_2"}
        ]
    }

    setup_youtube_mocks(monkeypatch, search_results)

    def fake_planner(history):
        return "first keyword"

    result = discovery.discover_creators(
        target_creators=2,
        max_searches=5,
        planner=fake_planner
    )

    assert result["total_found"] == 2
    assert result["searches_used"] == 1

    assert result["stop_reason"] == "Target creator count reached"


def test_discovery_uses_fallback_for_repeated_keyword(monkeypatch):
    search_results = {
        "first keyword": [],
        "fallback keyword": []
    }

    setup_youtube_mocks(monkeypatch, search_results)

    search_calls = []

    original_search = discovery.search_channels

    def tracked_search(query, max_results):
        search_calls.append(query)
        return original_search(query, max_results)

    monkeypatch.setattr(
        discovery,
        "search_channels",
        tracked_search
    )

    def fake_planner(history):
        return "first keyword"

    def fake_fallback(history):
        if len(history) == 2:
            return "fallback keyword"
        return None

    monkeypatch.setattr(
        discovery,
        "next_keyword",
        fake_fallback
    )

    result = discovery.discover_creators(
        target_creators=10,
        max_searches=3,
        planner=fake_planner
    )

    assert result["attempted_keywords"] == [
        "first keyword",
        "fallback keyword"
    ]

    assert search_calls == [
        "first keyword",
        "fallback keyword"
    ]

    assert result["searches_used"] == 2
    assert result["total_found"] == 0

    assert result["stop_reason"] == (
        "No unused fallback keywords available"
    )


# --------------------------------------------------
# Additional edge-case tests
# --------------------------------------------------

def test_repeated_creators_count_once(monkeypatch):
    search_results = {
        "keyword one": [
            {"channel_id": "creator_1"},
            {"channel_id": "creator_1"}
        ],
        "keyword two": [
            {"channel_id": "creator_1"},
            {"channel_id": "creator_1"}
        ]
    }

    setup_youtube_mocks(monkeypatch, search_results)

    def fake_planner(history):
        keywords = ["keyword one", "keyword two"]

        if len(history) < len(keywords):
            return keywords[len(history)]

        return None

    result = discovery.discover_creators(
        target_creators=5,
        max_searches=3,
        planner=fake_planner
    )

    assert result["total_found"] == 1
    assert len(result["creators"]) == 1

    assert result["creators"][0]["channel_id"] == "creator_1"

    assert result["search_history"][0]["found"] == 1
    assert result["search_history"][0]["eligible"] == 1

    assert result["search_history"][1]["found"] == 1
    assert result["search_history"][1]["eligible"] == 0

    assert sum(
        record["eligible"]
        for record in result["search_history"]
    ) == 1


def test_planner_returns_none_before_first_search(monkeypatch):
    search_calls = []

    monkeypatch.setattr(
        discovery,
        "search_channels",
        lambda query, max_results: search_calls.append(query) or []
    )

    result = discovery.discover_creators(
        target_creators=5,
        max_searches=3,
        planner=lambda history: None
    )

    assert len(search_calls) == 0
    assert result["searches_used"] == 0
    assert result["attempted_keywords"] == []

    assert result["stop_reason"] == "No search keyword available"


def test_planner_returns_none_after_one_search(monkeypatch):
    search_calls = []

    monkeypatch.setattr(
        discovery,
        "search_channels",
        lambda query, max_results: search_calls.append(query) or []
    )

    def fake_planner(history):
        if not history:
            return "first keyword"

        return None

    result = discovery.discover_creators(
        target_creators=5,
        max_searches=3,
        planner=fake_planner
    )

    assert len(search_calls) == 1
    assert search_calls == ["first keyword"]

    assert result["searches_used"] == 1

    assert result["stop_reason"] == "No search keyword available"


def test_search_budget_is_never_exceeded(monkeypatch):
    search_calls = []

    monkeypatch.setattr(
        discovery,
        "search_channels",
        lambda query, max_results: search_calls.append(query) or []
    )

    def never_ending_planner(history):
        return f"keyword-{len(history) + 1}"

    result = discovery.discover_creators(
        target_creators=10,
        max_searches=3,
        planner=never_ending_planner
    )

    assert len(search_calls) == 3
    assert result["searches_used"] == 3

    assert result["attempted_keywords"] == [
        "keyword-1",
        "keyword-2",
        "keyword-3"
    ]

    assert result["stop_reason"] == "Maximum search budget exhausted"


def test_api_error_preserves_previous_creators(monkeypatch):
    search_calls = []

    def fake_search(query, max_results):
        search_calls.append(query)

        if query == "second keyword":
            raise RuntimeError("YouTube API quota exceeded")

        return [{"channel_id": "creator_1"}]

    monkeypatch.setattr(
        discovery,
        "search_channels",
        fake_search
    )

    monkeypatch.setattr(
        discovery,
        "get_channel_details",
        lambda channel_ids: [
            make_channel(channel_id)
            for channel_id in channel_ids
        ]
    )

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        discovery,
        "get_latest_upload_date",
        lambda playlist_id: recent_date
    )

    def fake_planner(history):
        keywords = ["first keyword", "second keyword"]

        if len(history) < len(keywords):
            return keywords[len(history)]

        return None

    result = discovery.discover_creators(
        target_creators=5,
        max_searches=3,
        planner=fake_planner
    )

    assert search_calls == [
        "first keyword",
        "second keyword"
    ]

    assert result["searches_used"] == 2

    assert result["total_found"] == 1
    assert len(result["creators"]) == 1

    assert result["creators"][0]["channel_id"] == "creator_1"

    assert result["stop_reason"] == "api_error"
    assert result["api_error"] == "YouTube API quota exceeded"
