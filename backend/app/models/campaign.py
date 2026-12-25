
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


class CampaignResponse(BaseModel):
    message: str
    campaign: CampaignRequest
