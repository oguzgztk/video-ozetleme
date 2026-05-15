from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SummaryStyle(str, Enum):
    short = "short"
    detailed = "detailed"
    bullets = "bullets"
    chapters = "chapters"


class OutputLanguage(str, Enum):
    tr = "tr"
    en = "en"


class JobStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


class ProgressEvent(BaseModel):
    step: str
    message: str
    progress: int = Field(ge=0, le=100)


class JobCreateResponse(BaseModel):
    job_id: str
    source_key: str | None = None
    cache_hit: bool = False


class JobResult(BaseModel):
    job_id: str
    status: JobStatus
    summary: str | None = None
    title: str | None = None
    error: str | None = None
    metadata: dict[str, Any] | None = None


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
