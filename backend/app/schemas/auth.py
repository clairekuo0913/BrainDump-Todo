from __future__ import annotations

import uuid

from pydantic import BaseModel


class RegisterRequest(BaseModel):
    email: str
    name: str
    google_token: str


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    name: str
    has_notion: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
