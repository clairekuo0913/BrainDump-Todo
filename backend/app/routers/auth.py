from __future__ import annotations

import uuid
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.auth import RegisterRequest, TokenResponse, UserOut
from app.services.auth_service import create_jwt, encrypt_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse)
async def register(
    body: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """Register or login: upsert user, encrypt google token, return JWT."""
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    encrypted_google = encrypt_token(body.google_token)

    if user is None:
        user = User(
            email=body.email,
            name=body.name,
            google_token_encrypted=encrypted_google,
        )
        db.add(user)
    else:
        user.name = body.name
        user.google_token_encrypted = encrypted_google

    await db.commit()
    await db.refresh(user)

    access_token = create_jwt(str(user.id))
    return TokenResponse(
        access_token=access_token,
        user=UserOut(
            id=user.id,
            email=user.email,
            name=user.name,
            has_notion=user.notion_token_encrypted is not None,
        ),
    )


@router.get("/notion")
async def notion_redirect(
    current_user: User = Depends(get_current_user),
):
    """Redirect to Notion OAuth consent URL."""
    settings = get_settings()
    params = urlencode(
        {
            "client_id": settings.NOTION_CLIENT_ID,
            "redirect_uri": settings.NOTION_REDIRECT_URI,
            "response_type": "code",
            "owner": "user",
            "state": str(current_user.id),
        }
    )
    return RedirectResponse(f"https://api.notion.com/v1/oauth/authorize?{params}")


@router.get("/notion/callback")
async def notion_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Exchange Notion auth code for token, store encrypted, redirect to frontend."""
    settings = get_settings()

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://api.notion.com/v1/oauth/token",
            json={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.NOTION_REDIRECT_URI,
            },
            auth=(settings.NOTION_CLIENT_ID, settings.NOTION_CLIENT_SECRET),
        )

    if resp.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Notion token exchange failed: {resp.text}",
        )

    data = resp.json()
    notion_token = data["access_token"]

    # Look up user by state (user_id)
    try:
        user_id = uuid.UUID(state)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state parameter",
        ) from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.notion_token_encrypted = encrypt_token(notion_token)
    await db.commit()

    return RedirectResponse(f"{settings.FRONTEND_URL}/setup?notion=connected")
