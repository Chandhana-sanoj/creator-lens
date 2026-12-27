
from datetime import datetime, timezone

import backend.app.agents.creator_graph as creator_graph


def make_channel(channel_id):
    return {
        "channel_id": channel_id,
        "title": f"Creator {channel_id}",
        "subscriber_count": 10000,
        "hidden_subscriber_count": False,
        "uploads_playlist_id": f"playlist_{channel_id}"
    }


def setup_mocks(monkeypatch, search_results):
    def fake_search(query, max_results):
        return search_results.get(query, [])

    def fake_details(channel_ids):
        return [make_channel(cid) for cid in channel_ids]

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        creator_graph,
        "search_channels",
        fake_search,
        raising=False
    )

    monkeypatch.setattr(
        creator_graph,
        "get_channel_details",
        fake_details,
        raising=False
    )

    monkeypatch.setattr(
        creator_graph,
        "get_latest_upload_date",
        lambda playlist_id: recent_date,
        raising=False
    )


def test_graph_retries_and_reaches_target(monkeypatch):
    search_results = {
        "Malayalam skincare": [
            {"channel_id": "creator_1"}
        ],
        "Malayalam beauty": [
            {"channel_id": "creator_2"}
        ]
    }

    setup_mocks(monkeypatch, search_results)

    # Use the real single-search helper, but replace its API dependencies.
    from backend.app.services import creator_discovery

    monkeypatch.setattr(
        creator_discovery,
        "search_channels",
        lambda query, max_results: search_results.get(query, [])
    )

    monkeypatch.setattr(
        creator_discovery,
        "get_channel_details",
        lambda ids: [make_channel(cid) for cid in ids]
    )

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        creator_discovery,
        "get_latest_upload_date",
        lambda playlist_id: recent_date
    )

    result = creator_graph.build_creator_graph().invoke({
        "target_creators": 2,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "activity_days": 90,
        "max_searches": 3,
        "creators": [],
        "attempted_keywords": [],
        "search_history": [],
        "current_keyword": None,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "planner_history": [],
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "region": "Kerala"
    })

    assert len(result["creators"]) == 2
    assert result["searches_used"] == 2
    assert result["stop_reason"] == "Target creator count reached"

    assert result["attempted_keywords"] == [
        "Malayalam skincare",
        "Malayalam beauty"
    ]


def test_graph_stops_at_search_budget(monkeypatch):
    from backend.app.services import creator_discovery

    monkeypatch.setattr(
        creator_discovery,
        "search_channels",
        lambda query, max_results: []
    )

    result = creator_graph.build_creator_graph().invoke({
        "target_creators": 10,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "activity_days": 90,
        "max_searches": 2,
        "creators": [],
        "attempted_keywords": [],
        "search_history": [],
        "current_keyword": None,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "planner_history": [],
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "region": "Kerala"
    })

    assert result["searches_used"] == 2
    assert result["stop_reason"] == "Maximum search budget exhausted"

def test_graph_deduplicates_creators_across_searches(monkeypatch):
    from backend.app.services import creator_discovery

    search_results = {
        "Malayalam skincare": [
            {"channel_id": "creator_1"},
            {"channel_id": "creator_1"}
        ],
        "Malayalam beauty": [
            {"channel_id": "creator_1"},
            {"channel_id": "creator_2"}
        ]
    }

    search_calls = []

    def fake_search(query, max_results):
        search_calls.append(query)
        return search_results.get(query, [])

    monkeypatch.setattr(
        creator_discovery,
        "search_channels",
        fake_search
    )

    monkeypatch.setattr(
        creator_discovery,
        "get_channel_details",
        lambda ids: [make_channel(cid) for cid in ids]
    )

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        creator_discovery,
        "get_latest_upload_date",
        lambda playlist_id: recent_date
    )

    result = creator_graph.build_creator_graph().invoke({
        "target_creators": 2,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "activity_days": 90,
        "max_searches": 3,
        "creators": [],
        "attempted_keywords": [],
        "search_history": [],
        "planner_history": [],
        "current_keyword": None,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "region": "Kerala"
    })

    creator_ids = [
        creator["channel_id"]
        for creator in result["creators"]
    ]

    assert creator_ids == ["creator_1", "creator_2"]
    assert len(creator_ids) == 2

    assert result["search_history"][0]["found"] == 1
    assert result["search_history"][0]["eligible"] == 1

    assert result["search_history"][1]["found"] == 2
    assert result["search_history"][1]["eligible"] == 1

    assert result["searches_used"] == 2
    assert len(search_calls) == 2
    assert result["stop_reason"] == "Target creator count reached"

def test_graph_preserves_creators_after_api_error(monkeypatch):
    from backend.app.services import creator_discovery

    search_calls = []

    def fake_search(query, max_results):
        search_calls.append(query)

        if query == "Malayalam beauty":
            raise RuntimeError("YouTube API quota exceeded")

        return [{"channel_id": "creator_1"}]

    monkeypatch.setattr(
        creator_discovery,
        "search_channels",
        fake_search
    )

    monkeypatch.setattr(
        creator_discovery,
        "get_channel_details",
        lambda ids: [make_channel(cid) for cid in ids]
    )

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        creator_discovery,
        "get_latest_upload_date",
        lambda playlist_id: recent_date
    )

    result = creator_graph.build_creator_graph().invoke({
        "target_creators": 5,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "activity_days": 90,
        "max_searches": 3,
        "creators": [],
        "attempted_keywords": [],
        "search_history": [],
        "planner_history": [],
        "current_keyword": None,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "region": "Kerala",
    })

    assert len(result["creators"]) == 1
    assert result["creators"][0]["channel_id"] == "creator_1"

    assert result["searches_used"] == 2
    assert len(search_calls) == 2

    assert result["stop_reason"] == "api_error"
    assert result["api_error"] == "YouTube API quota exceeded"

def test_graph_rejects_repeated_keyword_and_uses_fallback(monkeypatch):
    from backend.app.services import creator_discovery

    search_results = {
        "Malayalam skincare": [],
        "Kerala beauty creators": [
            {"channel_id": "creator_1"}
        ]
    }

    search_calls = []

    def fake_search(query, max_results):
        search_calls.append(query)
        return search_results.get(query, [])

    monkeypatch.setattr(
        creator_discovery,
        "search_channels",
        fake_search
    )

    monkeypatch.setattr(
        creator_discovery,
        "get_channel_details",
        lambda ids: [make_channel(cid) for cid in ids]
    )

    recent_date = datetime.now(timezone.utc).isoformat()

    monkeypatch.setattr(
        creator_discovery,
        "get_latest_upload_date",
        lambda playlist_id: recent_date
    )

    planner_calls = 0

    def fake_planner(history, candidates=None):
        nonlocal planner_calls
        planner_calls += 1

        # First planning call.
        if planner_calls == 1:
            return "Malayalam skincare"

        # Simulate an LLM repeating its previous suggestion.
        if planner_calls == 2:
            return "Malayalam skincare"

        # Deterministic fallback after rejection.
        return "Kerala beauty creators"

    monkeypatch.setattr(
        creator_graph,
        "next_keyword",
        fake_planner
    )

    result = creator_graph.build_creator_graph().invoke({
        "target_creators": 1,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "activity_days": 90,
        "max_searches": 3,
        "creators": [],
        "attempted_keywords": [],
        "search_history": [],
        "planner_history": [],
        "current_keyword": None,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "region": "Kerala",
    })

    assert search_calls == [
        "Malayalam skincare",
        "Kerala beauty creators"
    ]

    assert result["attempted_keywords"] == search_calls
    assert result["searches_used"] == 2
    assert result["stop_reason"] == "Target creator count reached"

    assert any(
        record.get("status") == "rejected_duplicate"
        for record in result["planner_history"]
    )
def test_graph_uses_groq_planner_when_enabled(monkeypatch):
    from backend.app.services import creator_discovery

    planner_calls = []

    def fake_groq_planner(**kwargs):
        planner_calls.append(kwargs)
        return "Malayalam skincare"

    monkeypatch.setattr(
        creator_graph,
        "suggest_keyword",
        fake_groq_planner
    )

    monkeypatch.setattr(
        creator_discovery,
        "search_channels",
        lambda query, max_results: []
    )

    result = creator_graph.build_creator_graph().invoke({
        "target_creators": 1,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "activity_days": 90,
        "max_searches": 1,
        "creators": [],
        "search_history": [],
        "planner_history": [],
        "attempted_keywords": [],
        "current_keyword": None,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "region": "Kerala",
        "use_llm_planner": True,
    })

    assert len(planner_calls) == 1
    assert result["searches_used"] == 1
    assert result["search_history"][0]["keyword"] == "Malayalam skincare"