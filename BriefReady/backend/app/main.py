
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from app.analyzer import analyze_request

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="BriefReady API",
    description="AI-powered project requirements analysis",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"]
)


class AnalyzeRequest(BaseModel):
    request: str = Field(min_length=10, max_length=10000)

    @field_validator("request")
    @classmethod
    def validate_request(cls, value):
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Please enter a longer project request.")
        return value


@app.get("/")
def root():
    return {
        "name": "BriefReady API",
        "status": "running",
        "version": "2.0.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/analyze")
def analyze(payload: AnalyzeRequest):
    try:
        return analyze_request(payload.request)

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    except RuntimeError:
        logging.exception("BriefReady configuration or AI error")
        raise HTTPException(
            status_code=503,
            detail="AI service is not configured or is temporarily unavailable."
        )

    except Exception:
        logging.exception("BriefReady analysis endpoint failed")
        raise HTTPException(
            status_code=502,
            detail="Analysis failed. Please try again."
        )
