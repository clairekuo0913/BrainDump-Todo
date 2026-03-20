import json
import uuid
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_current_user
from app.models.user import User
from app.models.chat import ChatSession, ChatMessage
from app.schemas.chat import ChatRequest
from app.services.ai_chain import AIChain

router = APIRouter(prefix="/api", tags=["chat"])


def format_sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@router.post("/chat")
async def chat(
    request: ChatRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    # Get or create session
    if request.session_id:
        session_id = uuid.UUID(request.session_id)
        result = await db.execute(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user.id,
            )
        )
        session = result.scalar_one_or_none()
        if not session:
            session = ChatSession(id=session_id, user_id=user.id)
            db.add(session)
    else:
        session = ChatSession(user_id=user.id)
        db.add(session)
        await db.flush()

    # Save user message
    user_msg = ChatMessage(
        session_id=session.id,
        role="user",
        content=request.message,
    )
    db.add(user_msg)
    await db.flush()

    # Load chain state from last assistant message in session
    result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session.id, ChatMessage.role == "assistant")
        .order_by(ChatMessage.created_at.desc())
        .limit(1)
    )
    last_msg = result.scalar_one_or_none()
    chain_state = None
    if last_msg and last_msg.metadata_:
        chain_state = last_msg.metadata_.get("chain_state")

    # Get calendar context
    calendar_context = "No calendar events available."
    if user.google_token_encrypted:
        try:
            from app.services.calendar_service import CalendarService
            from app.services.auth_service import decrypt_token
            cal = CalendarService()
            google_token = decrypt_token(user.google_token_encrypted)
            events = await cal.get_today_events(google_token)
            if events:
                calendar_context = "Today's events:\n" + "\n".join(
                    f"- {e['title']} ({e['start']} to {e['end']})" for e in events
                )
        except Exception:
            pass  # Calendar is best-effort

    chain = AIChain()

    async def event_generator():
        final_chain_state = chain_state
        full_response_parts = []

        async for event in chain.process_message(request.message, chain_state, calendar_context):
            event_type = event.get("event", "")
            data = event.get("data", {})

            if event_type == "chain_state":
                final_chain_state = data
                continue

            if event_type in ("thinking", "question", "classified", "synced", "error", "token"):
                yield format_sse(event_type, data)

            if event_type in ("question", "classified"):
                full_response_parts.append(json.dumps({"event": event_type, **data}))

        # Save assistant message with chain state
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content="\n".join(full_response_parts) if full_response_parts else "",
            metadata_={"chain_state": final_chain_state} if final_chain_state else None,
        )
        db.add(assistant_msg)
        await db.commit()

        yield format_sse("done", {"session_id": str(session.id)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
