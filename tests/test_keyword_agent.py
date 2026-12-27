from types import SimpleNamespace

from backend.app.agents import keyword_agent


CANDIDATES = [
    "Malayalam skincare",
    "Malayalam beauty creators",
    "Kerala lifestyle creators"
]


def fake_response(content):
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=content)
            )
        ]
    )


def test_groq_selects_valid_keyword(monkeypatch):
    class FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    return fake_response("Malayalam skincare")

    monkeypatch.setattr(
        keyword_agent,
        "get_groq_client",
        lambda: FakeClient()
    )

    monkeypatch.setattr(
        keyword_agent,
        "get_groq_model",
        lambda: "test-model"
    )

    result = keyword_agent.suggest_keyword(
        niche="Beauty and Skincare",
        language="Malayalam",
        region="Kerala",
        candidates=CANDIDATES,
        history=[]
    )

    assert result == "Malayalam skincare"


def test_groq_invalid_keyword_uses_fallback(monkeypatch):
    class FakeClient:
        class chat:
            class completions:
                @staticmethod
                def create(**kwargs):
                    return fake_response("Random unrelated keyword")

    monkeypatch.setattr(
        keyword_agent,
        "get_groq_client",
        lambda: FakeClient()
    )

    monkeypatch.setattr(
        keyword_agent,
        "get_groq_model",
        lambda: "test-model"
    )

    result = keyword_agent.suggest_keyword(
        niche="Beauty and Skincare",
        language="Malayalam",
        region="Kerala",
        candidates=CANDIDATES,
        history=[]
    )

    assert result == "Malayalam skincare"


def test_groq_api_error_uses_fallback(monkeypatch):
    def failing_client():
        raise RuntimeError("Groq unavailable")

    monkeypatch.setattr(
        keyword_agent,
        "get_groq_client",
        failing_client
    )

    result = keyword_agent.suggest_keyword(
        niche="Beauty and Skincare",
        language="Malayalam",
        region="Kerala",
        candidates=CANDIDATES,
        history=[]
    )

    assert result == "Malayalam skincare"


def test_groq_returns_none_when_all_keywords_used(monkeypatch):
    history = [
        {"keyword": keyword, "found": 0, "eligible": 0}
        for keyword in CANDIDATES
    ]

    result = keyword_agent.suggest_keyword(
        niche="Beauty and Skincare",
        language="Malayalam",
        region="Kerala",
        candidates=CANDIDATES,
        history=history
    )

    assert result is None