from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.notion_config import NotionDatabase, SetupRequest
from app.services.notion_service import NotionService
from app.services.auth_service import decrypt_token

router = APIRouter(prefix="/api/notion", tags=["notion_config"])
notion_service = NotionService()


@router.get("/databases", response_model=list[NotionDatabase])
async def list_databases(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.notion_token_encrypted:
        raise HTTPException(status_code=400, detail="Notion not connected")
    token = decrypt_token(user.notion_token_encrypted)
    databases = await notion_service.list_databases(token)
    return databases


@router.post("/setup")
async def setup_notion(
    request: SetupRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user.notion_database_id = request.database_id
    user.field_mapping = request.field_mapping.model_dump()
    await db.commit()
    return {"status": "ok", "database_id": request.database_id}
