
from fastapi import FastAPI
from backend.app.api.campaigns import router as campaign_router

app = FastAPI(
    title="CreatorLens API",
    description="Agentic AI-powered creator discovery and research platform",
    version="0.1.0"
)


@app.get("/")
def home():
    return {
        "message": "Welcome to CreatorLens API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(campaign_router)
