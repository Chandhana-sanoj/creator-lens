
from backend.app.services.keyword_planner import next_keyword


def test_empty_history_returns_first_keyword():
    assert next_keyword([]) == "Malayalam skincare"


def test_tried_keyword_is_skipped_case_insensitively():
    history = [
        {
            "keyword": "MALAYALAM SKINCARE",
            "found": 5,
            "eligible": 2
        }
    ]

    assert next_keyword(history) == "Malayalam beauty"


def test_all_keywords_tried_returns_none():
    history = [
        {"keyword": "Malayalam skincare", "found": 5, "eligible": 2},
        {"keyword": "Malayalam beauty", "found": 4, "eligible": 1},
        {"keyword": "Kerala lifestyle", "found": 3, "eligible": 0}
    ]

    assert next_keyword(history) is None
