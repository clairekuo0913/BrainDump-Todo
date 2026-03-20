from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.models.user import User
from app.schemas.task import TaskCreate, TaskUpdate, TaskOut
from app.services.task_service import TaskService

router = APIRouter(prefix="/api", tags=["tasks"])
task_service = TaskService()


@router.get("/tasks", response_model=list[TaskOut])
async def list_tasks(
    gtd_type: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TaskOut]:
    tasks = await task_service.list_tasks(db, user.id, gtd_type)
    return [TaskOut.model_validate(t) for t in tasks]


@router.post("/tasks/confirm", response_model=list[TaskOut])
async def confirm_tasks(
    items: list[TaskCreate],
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[TaskOut]:
    """Batch confirm and save multiple classified items."""
    results = []
    for item in items:
        task = await task_service.create_task(db, user.id, item)
        background_tasks.add_task(task_service.sync_to_notion, task.id, user.id)
        results.append(TaskOut.model_validate(task))
    return results


@router.post("/tasks", response_model=TaskOut)
async def create_task(
    task: TaskCreate,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    created = await task_service.create_task(db, user.id, task)
    background_tasks.add_task(task_service.sync_to_notion, created.id, user.id)
    return TaskOut.model_validate(created)


@router.patch("/tasks/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: uuid.UUID,
    task: TaskUpdate,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TaskOut:
    updated = await task_service.update_task(db, task_id, user.id, task)
    if updated is None:
        raise HTTPException(status_code=404, detail="Task not found")
    background_tasks.add_task(task_service.sync_to_notion, updated.id, user.id)
    return TaskOut.model_validate(updated)
