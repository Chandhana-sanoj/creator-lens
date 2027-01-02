# CreatorLens

**An Agentic AI-powered creator discovery and research platform for D2C campaigns.**

CreatorLens helps brands discover potential content creators, evaluate campaign suitability, analyse audience feedback and prepare personalised outreach drafts.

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

## Synthetic Creator Evaluation

CreatorLens includes a synthetic evaluation pipeline to test campaign relevance classification and creator-type classification using Groq.

**Dataset**
- 40 synthetic creator profiles.
- Three campaign categories: women's footwear, T-shirts and sunscreen.
- Development set: 20 profiles.
- Held-out set: 20 profiles.
- Split generated with a fixed seed of 2027.
- Ground-truth labels are manually assigned.

**Evaluation dimensions**
- `label`: relevant, not_relevant or uncertain.
- `creator_type`: individual, business or uncertain.
- Evidence validation: model-provided evidence must match the supplied synthetic titles or description.

The evaluator receives only synthetic campaign, description and video-title data. Creator IDs, profile names, ground-truth labels and evaluation notes are excluded from model input.

The evaluator is kept separate from live YouTube discovery. Live YouTube API data is not submitted to this synthetic LLM evaluation pipeline.

### Development Evaluation Results

### Evaluation Results

The synthetic dataset contains 40 manually labelled creator profiles, divided into 20 development and 20 held-out cases using a fixed seed of 2027.

**Development set**

| Metric | Result |
|---|---:|
| Relevance accuracy | 20/20 (100%) |
| Creator-type accuracy | 17/20 (85%) |
| Evidence validation | 20/20 passed |

Three creator-type mismatches remained: LAB003, LAB013 and LAB024.

**Held-out set**

| Metric | Result |
|---|---:|
| Relevance accuracy | 20/20 (100%) |
| Creator-type accuracy | 19/20 (95%) |
| Evidence validation | 20/20 passed |
| Execution failures | 0 |

The only held-out mismatch was LAB015, where the ground-truth creator type was `individual` and the model predicted `uncertain`.

The evaluator prompt was frozen before the held-out run and was not modified after observing its results.

**Limitations:** These results measure performance on a small, manually constructed synthetic dataset. They should not be interpreted as production accuracy or evidence of equivalent performance on real YouTube creator profiles.

## Evaluation Files

- `data/evaluation/creator_relevance_seed.json`: Synthetic evaluation dataset and fixed split assignments.
- `backend/app/services/create_evaluation_split.py`: Generates the development and held-out split.
- `backend/app/services/evaluation_guardrails.py`: Validates model outputs and evidence.
- `backend/app/services/evaluator_runner.py`: Runs the synthetic evaluation using Groq.
- `data/evaluation/results/`: Local evaluation result snapshots.

## Project Status

In development.