
from fastapi import APIRouter
from backend.app.models.campaign import CampaignRequest, CampaignResponse

router = APIRouter(
    prefix="/campaigns",
    tags=["Campaigns"]
)


@router.post("/", response_model=CampaignResponse)
def create_campaign(request: CampaignRequest):
    return {
        "message": "Campaign request received",
        "campaign": request.model_dump()
    }
