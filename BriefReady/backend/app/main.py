
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from app.analyzer import analyze_request

app = FastAPI(
    title="BriefReady API",
    description="Evidence-aware project request analysis",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

class AnalyzeRequest(BaseModel):
    request: str = Field(min_length=10, max_length=10000)

    @field_validator("request")
    @classmethod
    def validate_request(cls, value):
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Please enter a project request of at least 10 characters.")
        return value

@app.get("/")
def root():
    return {
        "name": "BriefReady API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/api/analyze")
def analyze(payload: AnalyzeRequest):
    try:
        return analyze_request(payload.request)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Analysis failed. Please try again."
        ) from exc
