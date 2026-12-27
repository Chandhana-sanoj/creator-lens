import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq


ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)


def get_groq_client() -> Groq:
    api_key = os.getenv("CREATORLENS_GROQ_API_KEY")

    if not api_key:
        raise RuntimeError(
            "CREATORLENS_GROQ_API_KEY is missing from the environment"
        )

    return Groq(api_key=api_key)


def get_groq_model() -> str:
    return os.getenv(
        "CREATORLENS_GROQ_MODEL",
        "openai/gpt-oss-20b"
    )