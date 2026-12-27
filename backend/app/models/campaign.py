
from pydantic import BaseModel, Field
from typing import Optional

class CampaignRequest(BaseModel):
    product: str
    niche: str
    language: str
    target_creators: int = Field(gt=0, le=50)
    min_subscribers: Optional[int] = 0
    max_subscribers: Optional[int] = None
    region: Optional[str] = None
    activity_days: int = Field(default=90, gt=0, le=365)
    max_searches: int = Field(default=5, ge=1, le=10)

class CampaignResponse(BaseModel):
    message: str
    campaign: CampaignRequest
    creators: list[dict]
    eligible_found: int
    searches_used: int
    search_history: list[dict]
    stop_reason: Optional[str] = None
    api_error: Optional[str] = None
    region_verified: bool