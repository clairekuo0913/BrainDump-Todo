from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.models.user import User
from app.services.calendar_service import CalendarService
from app.services.auth_service import decrypt_token

router = APIRouter(prefix="/api/calendar", tags=["calendar"])
calendar_service = CalendarService()


@router.get("/today")
async def get_today(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.google_token_encrypted:
        raise HTTPException(status_code=400, detail="Google not connected")
    token = decrypt_token(user.google_token_encrypted)
    return await calendar_service.get_today_events(token)


@router.get("/week")
async def get_week(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not user.google_token_encrypted:
        raise HTTPException(status_code=400, detail="Google not connected")
    token = decrypt_token(user.google_token_encrypted)
    return await calendar_service.get_week_events(token)
