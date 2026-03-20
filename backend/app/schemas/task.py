from __future__ import annotations

import uuid
from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, alias_generators


class GTDType(str, Enum):
    project = "project"
    next_action = "next_action"
    waiting_for = "waiting_for"
    someday_maybe = "someday_maybe"
    reference = "reference"
    calendar = "calendar"


class TaskCreate(BaseModel):
    title: str
    gtd_type: GTDType
    status: str = "not_started"
    due_date: date | None = None
    project: str | None = None
    context: str | None = None
    notes: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    gtd_type: GTDType | None = None
    status: str | None = None
    due_date: date | None = None
    project: str | None = None
    context: str | None = None
    notes: str | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        alias_generator=alias_generators.to_camel,
        populate_by_name=True,
    )

    id: uuid.UUID
    title: str
    gtd_type: str
    status: str
    due_date: date | None = None
    project: str | None = None
    context: str | None = None
    notes: str | None = None
    notion_page_id: str | None = None
    notion_synced_at: datetime | None = None
    created_at: datetime | None = None
