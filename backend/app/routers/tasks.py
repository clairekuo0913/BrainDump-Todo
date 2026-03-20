from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.exceptions import NotionAPIError, NotionNotConfiguredError
from app.models.user import User
from app.models.sync_log import NotionSyncLog
from app.schemas.task import TaskCreate, TaskUpdate, TaskOut
from app.services.notion_service import NotionService
from app.services.notion_mapper import NotionMapper
from app.services.auth_service import decrypt_token

router = APIRouter(prefix="/api", tags=["tasks"])
notion_service = NotionService()


def _get_mapper(user: User) -> NotionMapper:
    if not user.notion_database_id or not user.field_mapping:
        raise NotionNotConfiguredError()
    return NotionMapper(user.field_mapping)


def _get_notion_token(user: User) -> str:
    if not user.notion_token_encrypted:
        raise NotionNotConfiguredError()
    return decrypt_token(user.notion_token_encrypted)


@router.get("/tasks")
async def list_tasks(
    gtd_type: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    token = _get_notion_token(user)
    mapper = _get_mapper(user)

    filters = None
    if gtd_type and mapper.mapping.get("gtd_type"):
        filters = {
            "property": mapper.mapping["gtd_type"],
            "select": {"equals": gtd_type},
        }

    pages = await notion_service.query_database(
        token, user.notion_database_id, filters
    )
    return [mapper.from_notion_page(page) for page in pages]


@router.post("/tasks")
async def create_task(
    task: TaskCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    token = _get_notion_token(user)
    mapper = _get_mapper(user)

    properties = mapper.to_notion_properties(task.model_dump(exclude_none=True))

    sync_log = NotionSyncLog(
        user_id=user.id,
        action="create",
        notion_page_id="",
        status="pending",
    )

    try:
        page = await notion_service.create_page(token, user.notion_database_id, properties)
        sync_log.notion_page_id = page["id"]
        sync_log.status = "success"
        db.add(sync_log)
        await db.commit()
        return mapper.from_notion_page(page)
    except Exception as e:
        sync_log.status = "failed"
        sync_log.error_message = str(e)
        db.add(sync_log)
        await db.commit()
        raise HTTPException(status_code=502, detail=f"Notion sync failed: {e}")


@router.patch("/tasks/{notion_page_id}")
async def update_task(
    notion_page_id: str,
    task: TaskUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    token = _get_notion_token(user)
    mapper = _get_mapper(user)

    updates = task.model_dump(exclude_none=True)
    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    properties = mapper.to_notion_properties(updates)

    sync_log = NotionSyncLog(
        user_id=user.id,
        action="update",
        notion_page_id=notion_page_id,
        status="pending",
    )

    try:
        page = await notion_service.update_page(token, notion_page_id, properties)
        sync_log.status = "success"
        db.add(sync_log)
        await db.commit()
        return mapper.from_notion_page(page)
    except Exception as e:
        sync_log.status = "failed"
        sync_log.error_message = str(e)
        db.add(sync_log)
        await db.commit()
        raise HTTPException(status_code=502, detail=f"Notion sync failed: {e}")


@router.post("/tasks/confirm")
async def confirm_tasks(
    items: list[TaskCreate],
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[dict]:
    """Batch confirm and sync multiple classified items to Notion."""
    results = []
    for item in items:
        result = await create_task(item, user, db)
        results.append(result)
    return results
