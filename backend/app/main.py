
import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
from typing import Any

from app import history

from app.analyzer import analyze_request

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="BriefReady API",
    description="AI-powered project requirements analysis",
    version="2.0.0"
)

history.init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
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


class ProjectCreate(BaseModel):
    title: str = Field(min_length=1, max_length=180)
    original_request: str = Field(min_length=10, max_length=10000)
    brief: str = Field(min_length=1, max_length=30000)
    snapshot: dict[str, Any] = Field(default_factory=dict)


class VersionCreate(BaseModel):
    brief: str = Field(min_length=1, max_length=30000)
    snapshot: dict[str, Any] = Field(default_factory=dict)
    change_note: str = Field(default="Updated project scope", max_length=300)


class ApprovalUpdate(BaseModel):
    status: str


@app.post("/api/projects")
def create_project(payload: ProjectCreate):
    return history.create_project(payload.title, payload.original_request, payload.brief, payload.snapshot)


@app.get("/api/projects")
def list_projects():
    return {"projects": history.list_projects()}


@app.get("/api/projects/{project_id}")
def get_project(project_id: str):
    project = history.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.post("/api/projects/{project_id}/versions")
def save_project_version(project_id: str, payload: VersionCreate):
    project = history.save_version(project_id, payload.brief, payload.snapshot, payload.change_note)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.patch("/api/projects/{project_id}/approval")
def update_project_approval(project_id: str, payload: ApprovalUpdate):
    try:
        project = history.set_approval(project_id, payload.status)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
