
# CreatorLens

**An Agentic AI-powered creator discovery and research platform for D2C campaigns.**

CreatorLens helps brands discover potential content creators, evaluate campaign suitability, analyse audience feedback and prepare personalized outreach drafts.

## Project Goals

- Discover creators through autonomous, tool-driven search.
- Retry searches when the eligible candidate count is insufficient.
- Analyse synthetic creator performance data.
- Evaluate Malayalam, Manglish and English audience comments.
- Match synthetic creators to campaign requirements.
- Generate outreach drafts with human approval.

## Technology Stack

- Python
- FastAPI
- LangGraph
- Groq API
- YouTube Data API v3
- PostgreSQL
- Pandas
- Streamlit
- Langfuse

## Data Sources and YouTube API Compliance

CreatorLens uses the YouTube Data API for channel discovery and displaying platform-provided statistics.

The initial version does not calculate custom engagement scores, sentiment scores, audience trust scores or creator rankings from live YouTube API data.

These intelligence features are demonstrated using synthetic creator profiles and independently authored, manually labelled research examples. No real YouTube comments will be copied into the independent dataset.

Any future use of derived analytics on YouTube API data will be subject to applicable developer policies, audit requirements and permissions.

## Evaluation

CreatorLens will evaluate its matching logic using at least 30–40 synthetic creator profiles, including strong, weak and borderline campaign matches.

The primary matching metric will be **Synthetic Creator Precision@10**, evaluated against human-reviewed relevance labels.

The discovery agent will also be tested for search retries, duplicate prevention, search-budget compliance and appropriate stopping decisions.

## Project Status

In development.
