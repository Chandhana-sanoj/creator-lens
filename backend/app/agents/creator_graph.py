
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, END
from backend.app.agents.keyword_agent import suggest_keyword
from backend.app.services.keyword_planner import next_keyword
from backend.app.services.creator_discovery import search_and_filter_once
from backend.app.services.keyword_planner import (
    next_keyword,
    generate_keywords
)
class CreatorGraphState(TypedDict):
    target_creators: int
    min_subscribers: int
    max_subscribers: int
    activity_days: int
    max_searches: int

    creators: list[dict]
    attempted_keywords: list[str]
    search_history: list[dict]
    use_llm_planner: bool
    current_keyword: Optional[str]
    searches_used: int
    stop_reason: Optional[str]
    api_error: Optional[str]
    planner_history: list[dict]
    niche: str
    language: str
    region: Optional[str]

def plan(state: CreatorGraphState):
    """Choose an unused keyword, with a deterministic fallback."""

    if len(state["creators"]) >= state["target_creators"]:
        return {"stop_reason": "Target creator count reached"}

    if state["searches_used"] >= state["max_searches"]:
        return {"stop_reason": "Maximum search budget exhausted"}

    planner_history = list(state.get("planner_history", []))

    candidates = generate_keywords(
        niche=state["niche"],
        language=state["language"],
        region=state.get("region")
    )

    if state.get("use_llm_planner", False):
        keyword = suggest_keyword(
            niche=state["niche"],
            language=state["language"],
            region=state.get("region"),
            candidates=candidates,
            history=planner_history
        )
    else:
        keyword = next_keyword(planner_history)

    if not keyword:
        return {"stop_reason": "No search keyword available"}

    attempted = {
        item.strip().lower()
        for item in state["attempted_keywords"]
    }

    if keyword.strip().lower() in attempted:
        planner_history.append({
            "keyword": keyword,
            "found": 0,
            "eligible": 0,
            "status": "rejected_duplicate"
        })

        # Ask the deterministic fallback for an unused keyword.
        keyword = next_keyword(planner_history, candidates)

        if not keyword:
            return {
                "planner_history": planner_history,
                "stop_reason": "No unused fallback keywords available"
            }

        if keyword.strip().lower() in attempted:
            return {
                "planner_history": planner_history,
                "stop_reason": "Fallback returned a repeated keyword"
            }

    return {
        "current_keyword": keyword.strip(),
        "planner_history": planner_history
    }

def search_and_filter(state: CreatorGraphState):
    """Execute exactly one search and update creator state."""

    keyword = state.get("current_keyword")

    if not keyword:
        return {}

    existing_creators = {
        creator["channel_id"]: creator
        for creator in state["creators"]
    }

    try:
        new_creators, search_record = search_and_filter_once(
            keyword=keyword,
            existing_creators=existing_creators,
            min_subscribers=state["min_subscribers"],
            max_subscribers=state["max_subscribers"],
            activity_days=state["activity_days"]
        )
    except RuntimeError as error:
        error_record = {
            "keyword": keyword,
            "found": 0,
            "eligible": 0,
            "status": "api_error",
            "attempted_keywords": (
                state["attempted_keywords"] + [keyword]
            ),
        }

        return {
            "search_history": state["search_history"] + [error_record],
            "searches_used": state["searches_used"] + 1,
            "stop_reason": "api_error",
            "api_error": str(error),
            "planner_history": (
                state.get("planner_history", []) + [error_record]
            ),
        }

    updated_creators = {
        **existing_creators,
        **new_creators
    }

    return {
        "creators": list(updated_creators.values()),
        "search_history": state["search_history"] + [search_record],
        "attempted_keywords": (
            state["attempted_keywords"] + [keyword]
        ),
        "searches_used": state["searches_used"] + 1,
        "current_keyword": None,
        "planner_history": (
            state.get("planner_history", []) + [search_record]
        ),
    }

def check(state: CreatorGraphState):
    """Decide whether discovery should continue."""

    if state.get("stop_reason") == "api_error":
        return {}

    if len(state["creators"]) >= state["target_creators"]:
        return {
            "stop_reason": "Target creator count reached"
        }

    if state["searches_used"] >= state["max_searches"]:
        return {
            "stop_reason": "Maximum search budget exhausted"
        }

    return {}

def route_after_check(state: CreatorGraphState):
    if state.get("stop_reason") == "api_error":
        return END

    if state.get("stop_reason"):
        return END

    return "plan"


def route_after_plan(state: CreatorGraphState):
    if state.get("stop_reason"):
        return END

    return "search_and_filter"

def build_creator_graph():
    graph = StateGraph(CreatorGraphState)

    graph.add_node("plan", plan)
    graph.add_node("search_and_filter", search_and_filter)
    graph.add_node("check", check)

    graph.set_entry_point("plan")

    graph.add_conditional_edges(
        "plan",
        route_after_plan,
        {
            "search_and_filter": "search_and_filter",
            END: END
        }
    )

    graph.add_edge("search_and_filter", "check")

    graph.add_conditional_edges(
        "check",
        route_after_check,
        {
            "plan": "plan",
            END: END
        }
    )

    return graph.compile()
