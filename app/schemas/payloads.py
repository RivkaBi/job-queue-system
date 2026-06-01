from typing import Any
from pydantic import BaseModel, Field, HttpUrl


class EmailPayload(BaseModel):
    to: str = Field(min_length=3)
    subject: str = Field(min_length=1)
    body: str = Field(min_length=1)


class WebhookPayload(BaseModel):
    url: HttpUrl
    method: str = "POST"
    body: dict[str, Any] = Field(default_factory=dict)


class ReportPayload(BaseModel):
    report_name: str = Field(min_length=1)
    parameters: dict[str, Any] = Field(default_factory=dict)


class BatchPayload(BaseModel):
    items: list[dict[str, Any]] = Field(min_length=1)