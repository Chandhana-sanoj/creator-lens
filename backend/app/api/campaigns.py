
from fastapi import APIRouter

from backend.app.models.campaign import (
    CampaignRequest,
    CampaignResponse
)
from backend.app.agents.creator_graph import build_creator_graph

router = APIRouter(
    prefix="/campaigns",
    tags=["Campaigns"]
)

creator_graph = build_creator_graph()


@router.post("/", response_model=CampaignResponse)
def create_campaign(request: CampaignRequest):

    initial_state = {
        "target_creators": request.target_creators,
        "min_subscribers": request.min_subscribers or 0,
        "max_subscribers": (
            request.max_subscribers
            if request.max_subscribers is not None
            else 50000
        ),
        "activity_days": request.activity_days,
        "max_searches": request.max_searches,
        "creators": [],
        "attempted_keywords": [],
        "search_history": [],
        "planner_history": [],
        "current_keyword": None,
        "niche": request.niche,
        "language": request.language,
        "region": request.region,
        "searches_used": 0,
        "stop_reason": None,
        "api_error": None,
        "use_llm_planner": True,
    }

    result = creator_graph.invoke(initial_state)

    return {
        "message": "Creator discovery completed",
        "campaign": request,
        "creators": result["creators"][:request.target_creators],
        "eligible_found": len(result["creators"]),
        "searches_used": result["searches_used"],
        "search_history": result["search_history"],
        "stop_reason": result["stop_reason"],
        "api_error": result["api_error"],
        "region_verified": False
    }
