from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_create_campaign():
    payload = {
        "product": "Sunscreen",
        "niche": "Beauty and Skincare",
        "language": "Malayalam",
        "target_creators": 10,
        "min_subscribers": 1000,
        "max_subscribers": 50000,
        "region": "Kerala"
    }

    response = client.post("/campaigns/", json=payload)

    assert response.status_code == 200
    assert response.json()["campaign"]["product"] == "Sunscreen"


def test_invalid_campaign():
    payload = {
        "product": "Sunscreen",
        "niche": "Beauty",
        "language": "Malayalam",
        "target_creators": 100
    }

    response = client.post("/campaigns/", json=payload)

    assert response.status_code == 422