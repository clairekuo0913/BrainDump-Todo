from __future__ import annotations

from pydantic import BaseModel


class NotionDatabase(BaseModel):
    id: str
    title: str


class FieldMappingSchema(BaseModel):
    name: str
    gtd_type: str
    status: str
    due_date: str = ""
    project: str = ""
    context: str = ""
    notes: str = ""


class SetupRequest(BaseModel):
    database_id: str
    field_mapping: FieldMappingSchema
