from datetime import datetime, timedelta, timezone

from backend.app.services.creator_filter import filter_by_recent_upload


def test_recent_upload_is_eligible():
    recent_date = (
        datetime.now(timezone.utc) - timedelta(days=15)
    ).isoformat()

    channels = [
        {"title": "Creator A", "latest_upload_date": recent_date}
    ]

    result = filter_by_recent_upload(channels)

    assert len(result) == 1


def test_old_upload_is_not_eligible():
    old_date = (
        datetime.now(timezone.utc) - timedelta(days=120)
    ).isoformat()

    channels = [
        {"title": "Creator B", "latest_upload_date": old_date}
    ]

    result = filter_by_recent_upload(channels)

    assert len(result) == 0


def test_missing_upload_date_is_not_eligible():
    channels = [
        {"title": "Creator C", "latest_upload_date": None}
    ]

    result = filter_by_recent_upload(channels)

    assert len(result) == 0