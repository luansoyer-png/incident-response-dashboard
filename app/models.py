"""Pydantic schemas for Incident Response Dashboard API."""

from typing import Optional
from pydantic import BaseModel, Field, field_validator

from .database import CATEGORIES, SEVERITIES, STATUSES


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=160)
    category: str
    severity: str
    occurred_at: str = Field(..., min_length=10, max_length=32)
    assignee: str = Field(..., min_length=2, max_length=80)
    description: str = Field(..., min_length=5, max_length=2000)
    evidence: str = Field(default="", max_length=2000)
    status: str = Field(default="OPEN")

    @field_validator("category")
    @classmethod
    def check_category(cls, v: str) -> str:
        if v not in CATEGORIES:
            raise ValueError(f"Invalid category. Allowed: {', '.join(CATEGORIES)}")
        return v

    @field_validator("severity")
    @classmethod
    def check_severity(cls, v: str) -> str:
        upper = v.upper()
        if upper not in SEVERITIES:
            raise ValueError(f"Invalid severity. Allowed: {', '.join(SEVERITIES)}")
        return upper

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        upper = v.upper()
        if upper not in STATUSES:
            raise ValueError(f"Invalid status. Allowed: {', '.join(STATUSES)}")
        return upper


class StatusUpdate(BaseModel):
    status: str
    author: str = Field(..., min_length=2, max_length=80)
    notes: str = Field(default="", max_length=1000)

    @field_validator("status")
    @classmethod
    def check_status(cls, v: str) -> str:
        upper = v.upper()
        if upper not in STATUSES:
            raise ValueError(f"Invalid status. Allowed: {', '.join(STATUSES)}")
        return upper


class TimelineActionCreate(BaseModel):
    action_type: str = Field(..., min_length=2, max_length=40)
    author: str = Field(..., min_length=2, max_length=80)
    notes: str = Field(..., min_length=3, max_length=1500)
