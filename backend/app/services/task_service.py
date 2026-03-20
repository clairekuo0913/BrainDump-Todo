from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.models.user import User
from app.models.sync_log import NotionSyncLog
from app.schemas.task import TaskCreate, TaskUpdate

logger = logging.getLogger(__name__)


class TaskService:
    async def create_task(self, db: AsyncSession, user_id: uuid.UUID, data: TaskCreate) -> Task:
        task = Task(
            user_id=user_id,
            title=data.title,
            gtd_type=data.gtd_type.value if hasattr(data.gtd_type, "value") else data.gtd_type,
            status=data.status,
            due_date=data.due_date,
            project=data.project,
            context=data.context,
            notes=data.notes,
        )
        db.add(task)
        await db.commit()
        await db.refresh(task)
        return task

    async def list_tasks(self, db: AsyncSession, user_id: uuid.UUID, gtd_type: str | None = None) -> list[Task]:
        stmt = select(Task).where(Task.user_id == user_id)
        if gtd_type:
            stmt = stmt.where(Task.gtd_type == gtd_type)
        stmt = stmt.order_by(Task.created_at.desc())
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def get_task(self, db: AsyncSession, task_id: uuid.UUID, user_id: uuid.UUID) -> Task | None:
        stmt = select(Task).where(Task.id == task_id, Task.user_id == user_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    async def update_task(self, db: AsyncSession, task_id: uuid.UUID, user_id: uuid.UUID, data: TaskUpdate) -> Task | None:
        task = await self.get_task(db, task_id, user_id)
        if task is None:
            return None
        updates = data.model_dump(exclude_none=True)
        for key, value in updates.items():
            if key == "gtd_type" and hasattr(value, "value"):
                value = value.value
            setattr(task, key, value)
        await db.commit()
        await db.refresh(task)
        return task

    async def sync_to_notion(self, task_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """Background task: sync a task to Notion if user has it configured. Never raises."""
        from app.db.session import AsyncSessionLocal
        from app.services.notion_service import NotionService
        from app.services.notion_mapper import NotionMapper
        from app.services.auth_service import decrypt_token

        async with AsyncSessionLocal() as db:
            try:
                stmt = select(User).where(User.id == user_id)
                result = await db.execute(stmt)
                user = result.scalar_one_or_none()
                if not user or not user.notion_token_encrypted or not user.notion_database_id or not user.field_mapping:
                    return

                stmt = select(Task).where(Task.id == task_id)
                result = await db.execute(stmt)
                task = result.scalar_one_or_none()
                if not task:
                    return

                token = decrypt_token(user.notion_token_encrypted)
                mapper = NotionMapper(user.field_mapping)
                notion_service = NotionService()

                task_data = {
                    "title": task.title,
                    "gtd_type": task.gtd_type,
                    "status": task.status,
                }
                if task.due_date:
                    task_data["due_date"] = task.due_date.isoformat()
                if task.project:
                    task_data["project"] = task.project
                if task.context:
                    task_data["context"] = task.context
                if task.notes:
                    task_data["notes"] = task.notes

                properties = mapper.to_notion_properties(task_data)

                sync_log = NotionSyncLog(
                    user_id=user_id,
                    action="update" if task.notion_page_id else "create",
                    notion_page_id=task.notion_page_id or "",
                    status="pending",
                )

                if task.notion_page_id:
                    await notion_service.update_page(token, task.notion_page_id, properties)
                else:
                    page = await notion_service.create_page(token, user.notion_database_id, properties)
                    task.notion_page_id = page["id"]

                task.notion_synced_at = datetime.now(timezone.utc)
                sync_log.notion_page_id = task.notion_page_id
                sync_log.status = "success"
                db.add(sync_log)
                await db.commit()

            except Exception as e:
                logger.error("Notion sync failed for task %s: %s", task_id, e)
                try:
                    sync_log = NotionSyncLog(
                        user_id=user_id,
                        action="create",
                        notion_page_id=str(task_id),
                        status="failed",
                        error_message=str(e),
                    )
                    db.add(sync_log)
                    await db.commit()
                except Exception:
                    pass
