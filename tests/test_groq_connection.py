import os
import pytest
from backend.app.tools.groq_client import (
    get_groq_client,
    get_groq_model
)
@pytest.mark.skipif(
    os.getenv("RUN_GROQ_INTEGRATION") != "1",
    reason="Live Groq test is disabled by default"
)
def test_groq_connection():
    client = get_groq_client()
    model = get_groq_model()

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly: CreatorLens connected"
            }
        ],
        max_completion_tokens=256
    )

    assert response.choices[0].message.content
    print(response.choices[0].message.content)