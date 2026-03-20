from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch

from app.services.ai_chain import AIChain


@pytest.mark.asyncio
async def test_parse_stage_extracts_items():
    """Test that Stage 1 (Parse) extracts items from brain dump."""
    mock_response = {
        "type": "function_call",
        "name": "parse_items",
        "arguments": {
            "items": [
                {"raw": "buy milk", "title": "Buy milk", "is_actionable": True},
                {"raw": "dentist 3pm", "title": "Dentist at 3pm", "is_actionable": True},
            ]
        },
    }

    chain = AIChain()
    events = []

    with patch.object(chain.client, "chat_completion", new_callable=AsyncMock, return_value=mock_response):
        with patch.object(chain.client, "stream_chat_completion") as mock_stream:

            async def mock_gen(*args, **kwargs):
                yield {"type": "content_complete", "content": "[CLEAR] This item is clear."}

            mock_stream.side_effect = mock_gen

            async for event in chain.process_message("buy milk and dentist 3pm"):
                events.append(event)

    event_types = [e["event"] for e in events]
    assert "thinking" in event_types


@pytest.mark.asyncio
async def test_clarify_stage_asks_questions():
    """Test that Stage 2 asks questions for unclear items."""
    parse_response = {
        "type": "function_call",
        "name": "parse_items",
        "arguments": {
            "items": [
                {"raw": "report thing", "title": "Report thing", "is_actionable": True},
            ]
        },
    }

    chain = AIChain()
    events = []

    with patch.object(chain.client, "chat_completion", new_callable=AsyncMock, return_value=parse_response):
        with patch.object(chain.client, "stream_chat_completion") as mock_stream:

            async def mock_gen(*args, **kwargs):
                yield {"type": "content_complete", "content": "What kind of report? When is it due?"}

            mock_stream.side_effect = mock_gen

            async for event in chain.process_message("report thing"):
                events.append(event)

    question_events = [e for e in events if e.get("event") == "question"]
    assert len(question_events) > 0
    assert question_events[0]["data"]["is_clear"] is False


@pytest.mark.asyncio
async def test_organize_stage_classifies():
    """Test that Stage 3 classifies items."""
    classify_response = {
        "type": "function_call",
        "name": "classify_items",
        "arguments": {
            "items": [
                {
                    "id": 1,
                    "title": "Buy milk",
                    "gtd_type": "next_action",
                    "status": "not_started",
                    "context": "@errands",
                }
            ]
        },
    }

    chain = AIChain()
    chain_state = {
        "items": [
            {"id": 1, "raw": "buy milk", "title": "Buy milk", "status": "ready_to_classify", "context": ["User: from the store"]},
        ],
        "stage": "organize",
        "pending_item_id": None,
    }

    events = []
    with patch.object(chain.client, "chat_completion", new_callable=AsyncMock, return_value=classify_response):
        async for event in chain.process_message("", chain_state):
            events.append(event)

    classified = [e for e in events if e.get("event") == "classified"]
    assert len(classified) == 1
    assert classified[0]["data"]["gtd_type"] == "next_action"


@pytest.mark.asyncio
async def test_openai_error_yields_error_event():
    """Test that OpenAI failures produce error SSE events."""
    chain = AIChain()
    events = []

    with patch.object(chain.client, "chat_completion", new_callable=AsyncMock, side_effect=Exception("API down")):
        async for event in chain.process_message("test message"):
            events.append(event)

    error_events = [e for e in events if e.get("event") == "error"]
    assert len(error_events) > 0
