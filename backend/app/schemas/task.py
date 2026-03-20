from __future__ import annotations

from datetime import date
from enum import Enum

from pydantic import BaseModel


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
    id: str
    notion_page_id: str
    title: str
    gtd_type: GTDType | None = None
    status: str | None = None
    due_date: date | None = None
    project: str | None = None
    context: str | None = None
    notes: str | None = None
