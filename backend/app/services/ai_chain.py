import json
import uuid
import logging
from typing import AsyncGenerator
from app.services.openai_client import OpenAIClient
from app.services.ai_prompts import (
    PARSE_SYSTEM_PROMPT, PARSE_TOOLS,
    CLARIFY_SYSTEM_PROMPT,
    ORGANIZE_SYSTEM_PROMPT, ORGANIZE_TOOLS,
)

logger = logging.getLogger(__name__)


class AIChain:
    def __init__(self):
        self.client = OpenAIClient()

    async def process_message(
        self,
        user_message: str,
        chain_state: dict | None = None,
        calendar_context: str = "No calendar events available.",
    ) -> AsyncGenerator[dict, None]:
        """Process a user message through the GTD chain. Yields SSE event dicts."""

        if chain_state is None:
            # New brain dump — start from Stage 1
            chain_state = {"items": [], "stage": "parse", "pending_item_id": None}

        stage = chain_state.get("stage", "parse")

        if stage == "parse":
            async for event in self._stage_parse(user_message, chain_state):
                yield event
        elif stage == "clarify":
            async for event in self._stage_clarify(user_message, chain_state, calendar_context):
                yield event
        elif stage == "organize":
            async for event in self._stage_organize(chain_state):
                yield event

    async def _stage_parse(self, user_message: str, chain_state: dict) -> AsyncGenerator[dict, None]:
        """Stage 1: Parse brain dump into items."""
        yield {"event": "thinking", "data": {"stage": "parse"}}

        messages = [
            {"role": "system", "content": PARSE_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ]

        try:
            response = await self.client.chat_completion(messages, tools=PARSE_TOOLS)
        except Exception as e:
            logger.error("AI parse error: %s", e)
            yield {"event": "error", "data": {"message": "Failed to parse your brain dump. Please try again."}}
            return

        if response["type"] == "function_call" and response["name"] == "parse_items":
            items = response["arguments"]["items"]
            for i, item in enumerate(items):
                item["id"] = i + 1
                item["status"] = "needs_clarify"
                item["context"] = []
            chain_state["items"] = items
            chain_state["stage"] = "clarify"
            chain_state["pending_item_id"] = None

            # Move to clarify stage for each item
            async for event in self._advance_clarify(chain_state, "No calendar events available."):
                yield event

        yield {"event": "chain_state", "data": chain_state}

    async def _advance_clarify(self, chain_state: dict, calendar_context: str) -> AsyncGenerator[dict, None]:
        """Find next item needing clarification and process it."""
        items = chain_state["items"]

        for item in items:
            if item["status"] == "needs_clarify":
                chain_state["pending_item_id"] = item["id"]
                yield {"event": "thinking", "data": {"stage": "clarify", "item_id": item["id"]}}

                context_str = "\n".join(item.get("context", [])) or "None yet"
                prompt = CLARIFY_SYSTEM_PROMPT.format(
                    item_title=item["title"],
                    item_raw=item["raw"],
                    context=context_str,
                    calendar_context=calendar_context,
                )

                messages = [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": f"Please help me clarify: {item['title']}"},
                ]

                full_response = ""
                try:
                    async for chunk in self.client.stream_chat_completion(messages):
                        if chunk["type"] == "token":
                            yield {"event": "token", "data": {"item_id": item["id"], "token": chunk["content"]}}
                            full_response += chunk["content"]
                        elif chunk["type"] == "content_complete":
                            full_response = chunk["content"]
                except Exception as e:
                    logger.error("AI clarify error: %s", e)
                    yield {"event": "error", "data": {"message": f"Failed to clarify item: {item['title']}"}}
                    return

                if full_response.strip().startswith("[CLEAR]"):
                    item["status"] = "ready_to_classify"
                    item["context"].append(full_response)
                    yield {"event": "question", "data": {"item_id": item["id"], "text": full_response, "is_clear": True}}
                    continue
                else:
                    yield {"event": "question", "data": {"item_id": item["id"], "text": full_response, "is_clear": False}}
                    return  # Wait for user response

        # All items clarified — move to organize
        ready_items = [i for i in items if i["status"] in ("ready_to_classify", "needs_clarify")]
        if ready_items:
            chain_state["stage"] = "organize"
            async for event in self._stage_organize(chain_state):
                yield event

    async def _stage_clarify(self, user_message: str, chain_state: dict, calendar_context: str) -> AsyncGenerator[dict, None]:
        """Stage 2: Process user's clarification answer."""
        pending_id = chain_state.get("pending_item_id")
        items = chain_state["items"]

        for item in items:
            if item["id"] == pending_id:
                item["context"].append(f"User: {user_message}")
                item["status"] = "ready_to_classify"
                break

        # Continue with next items
        async for event in self._advance_clarify(chain_state, calendar_context):
            yield event

        yield {"event": "chain_state", "data": chain_state}

    async def _stage_organize(self, chain_state: dict) -> AsyncGenerator[dict, None]:
        """Stage 3: Classify all items into GTD buckets."""
        yield {"event": "thinking", "data": {"stage": "organize"}}

        items = chain_state["items"]
        items_summary = []
        for item in items:
            context_str = "\n".join(item.get("context", []))
            items_summary.append(f"Item {item['id']}: {item['title']} (original: {item['raw']})\nClarification: {context_str}")

        messages = [
            {"role": "system", "content": ORGANIZE_SYSTEM_PROMPT},
            {"role": "user", "content": "Classify these items:\n\n" + "\n\n".join(items_summary)},
        ]

        try:
            response = await self.client.chat_completion(messages, tools=ORGANIZE_TOOLS)
        except Exception as e:
            logger.error("AI organize error: %s", e)
            yield {"event": "error", "data": {"message": "Failed to classify items. Please try again."}}
            return

        if response["type"] == "function_call" and response["name"] == "classify_items":
            classified = response["arguments"]["items"]
            for cl in classified:
                yield {"event": "classified", "data": cl}
                for item in items:
                    if item["id"] == cl["id"]:
                        item["status"] = "classified"
                        item["classification"] = cl
                        break

        chain_state["stage"] = "done"
        yield {"event": "chain_state", "data": chain_state}
