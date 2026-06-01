from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

from app.schemas.payloads import (
    BatchPayload,
    EmailPayload,
    ReportPayload,
    WebhookPayload,
)


class JobCreate(BaseModel):
    idempotency_key: str = Field(min_length=1, max_length=255)
    type: str
    payload: dict[str, Any]
    priority: int = Field(default=0, ge=0, le=100)
    max_attempts: int = Field(default=3, ge=1, le=10)
    scheduled_at: datetime | None = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, value: str) -> str:
        allowed = {"EMAIL", "WEBHOOK", "REPORT", "BATCH"}

        if value not in allowed:
            raise ValueError("type must be one of: EMAIL, WEBHOOK, REPORT, BATCH")

        return value

    @field_validator("payload")
    @classmethod
    def validate_payload(cls, value: dict[str, Any], info):
        job_type = info.data.get("type")

        if job_type == "EMAIL":
            return EmailPayload(**value).model_dump()

        if job_type == "WEBHOOK":
            return WebhookPayload(**value).model_dump(mode="json")

        if job_type == "REPORT":
            return ReportPayload(**value).model_dump()

        if job_type == "BATCH":
            return BatchPayload(**value).model_dump()

        return value


class JobSummaryResponse(BaseModel):
    id: str
    type: str
    status: str
    priority: int
    attempts: int
    max_attempts: int
    progress: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class JobResponse(BaseModel):
    id: str
    idempotency_key: str
    type: str
    payload: dict[str, Any]
    status: str
    priority: int
    attempts: int
    max_attempts: int
    scheduled_at: datetime | None
    next_run_at: datetime
    locked_by: str | None
    locked_until: datetime | None
    heartbeat_at: datetime | None
    progress: int
    result: dict[str, Any] | None
    error: str | None
    created_at: datetime
    updated_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}