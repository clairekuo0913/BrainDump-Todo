"""AI client with Gemini (primary) and Claude (fallback).

Exposes the same interface as before: chat_completion() and stream_chat_completion().
Tool definitions use OpenAI-style format internally, converted per provider.
"""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

from app.config import get_settings

logger = logging.getLogger(__name__)


def _tools_to_gemini(tools: list[dict]) -> list[dict]:
    """Convert OpenAI-style tool defs to Gemini function declarations."""
    declarations = []
    for tool in tools:
        fn = tool["function"]
        # Strip unsupported keys like "nullable" from properties
        params = _clean_schema(fn["parameters"])
        declarations.append({
            "name": fn["name"],
            "description": fn.get("description", ""),
            "parameters": params,
        })
    return declarations


def _clean_schema(schema: dict) -> dict:
    """Remove keys Gemini doesn't support (like 'nullable')."""
    cleaned = {}
    for k, v in schema.items():
        if k == "nullable":
            continue
        if isinstance(v, dict):
            cleaned[k] = _clean_schema(v)
        elif isinstance(v, list):
            cleaned[k] = [_clean_schema(i) if isinstance(i, dict) else i for i in v]
        else:
            cleaned[k] = v
    return cleaned


def _tools_to_claude(tools: list[dict]) -> list[dict]:
    """Convert OpenAI-style tool defs to Anthropic tool format."""
    result = []
    for tool in tools:
        fn = tool["function"]
        result.append({
            "name": fn["name"],
            "description": fn.get("description", ""),
            "input_schema": fn["parameters"],
        })
    return result


def _messages_to_claude(messages: list[dict]) -> tuple[str | None, list[dict]]:
    """Convert OpenAI-style messages to Anthropic format (separate system prompt)."""
    system = None
    claude_messages = []
    for msg in messages:
        if msg["role"] == "system":
            system = msg["content"]
        else:
            claude_messages.append({"role": msg["role"], "content": msg["content"]})
    return system, claude_messages


class GeminiProvider:
    """Google Gemini API provider."""

    def __init__(self):
        settings = get_settings()
        from google import genai
        self._genai = genai
        self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.model = settings.GEMINI_MODEL

    async def chat_completion(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        from google.genai import types

        contents = self._build_contents(messages)
        config: dict = {}
        tool_defs = None

        if tools:
            declarations = _tools_to_gemini(tools)
            tool_defs = [types.Tool(function_declarations=declarations)]

        response = await self._client.aio.models.generate_content(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(tools=tool_defs) if tool_defs else None,
        )

        return self._parse_response(response)

    async def stream_chat_completion(self, messages: list[dict], tools: list[dict] | None = None) -> AsyncGenerator[dict, None]:
        from google.genai import types

        contents = self._build_contents(messages)
        tool_defs = None

        if tools:
            declarations = _tools_to_gemini(tools)
            tool_defs = [types.Tool(function_declarations=declarations)]

        content_buffer = ""
        stream = await self._client.aio.models.generate_content_stream(
            model=self.model,
            contents=contents,
            config=types.GenerateContentConfig(tools=tool_defs) if tool_defs else None,
        )
        async for chunk in stream:
            # Check for function calls
            if chunk.candidates and chunk.candidates[0].content and chunk.candidates[0].content.parts:
                for part in chunk.candidates[0].content.parts:
                    if hasattr(part, "function_call") and part.function_call:
                        fc = part.function_call
                        args = dict(fc.args) if fc.args else {}
                        yield {
                            "type": "function_call",
                            "name": fc.name,
                            "arguments": args,
                        }
                        return
                    if hasattr(part, "text") and part.text:
                        content_buffer += part.text
                        yield {"type": "token", "content": part.text}

        if content_buffer:
            yield {"type": "content_complete", "content": content_buffer}

    def _build_contents(self, messages: list[dict]) -> list[dict]:
        """Convert OpenAI messages to Gemini contents format."""
        from google.genai import types

        contents = []
        system_parts = []

        for msg in messages:
            if msg["role"] == "system":
                system_parts.append(msg["content"])
            elif msg["role"] == "user":
                text = msg["content"]
                if system_parts:
                    text = "\n\n".join(system_parts) + "\n\n" + text
                    system_parts = []
                contents.append(types.Content(role="user", parts=[types.Part(text=text)]))
            elif msg["role"] == "assistant":
                contents.append(types.Content(role="model", parts=[types.Part(text=msg["content"])]))

        # If only system messages remain, add as user
        if system_parts and not contents:
            contents.append(types.Content(role="user", parts=[types.Part(text="\n\n".join(system_parts))]))

        return contents

    def _parse_response(self, response) -> dict:
        """Parse Gemini response into standard format."""
        candidate = response.candidates[0]
        for part in candidate.content.parts:
            if hasattr(part, "function_call") and part.function_call:
                fc = part.function_call
                args = dict(fc.args) if fc.args else {}
                return {
                    "type": "function_call",
                    "name": fc.name,
                    "arguments": args,
                }
            if hasattr(part, "text") and part.text:
                return {"type": "content", "content": part.text}
        return {"type": "content", "content": ""}


class ClaudeProvider:
    """Anthropic Claude API provider."""

    def __init__(self):
        settings = get_settings()
        import anthropic
        self._client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.ANTHROPIC_MODEL

    async def chat_completion(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        system, claude_messages = _messages_to_claude(messages)
        kwargs: dict = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": claude_messages,
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = _tools_to_claude(tools)

        response = await self._client.messages.create(**kwargs)
        return self._parse_response(response)

    async def stream_chat_completion(self, messages: list[dict], tools: list[dict] | None = None) -> AsyncGenerator[dict, None]:
        system, claude_messages = _messages_to_claude(messages)
        kwargs: dict = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": claude_messages,
        }
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = _tools_to_claude(tools)

        content_buffer = ""
        tool_name = ""
        tool_input_json = ""

        async with self._client.messages.stream(**kwargs) as stream:
            async for event in stream:
                if event.type == "content_block_start":
                    if hasattr(event.content_block, "type"):
                        if event.content_block.type == "tool_use":
                            tool_name = event.content_block.name
                            tool_input_json = ""
                elif event.type == "content_block_delta":
                    if hasattr(event.delta, "text"):
                        content_buffer += event.delta.text
                        yield {"type": "token", "content": event.delta.text}
                    elif hasattr(event.delta, "partial_json"):
                        tool_input_json += event.delta.partial_json
                elif event.type == "content_block_stop":
                    if tool_name:
                        yield {
                            "type": "function_call",
                            "name": tool_name,
                            "arguments": json.loads(tool_input_json) if tool_input_json else {},
                        }
                        tool_name = ""
                        tool_input_json = ""

        if content_buffer and not tool_name:
            yield {"type": "content_complete", "content": content_buffer}

    def _parse_response(self, response) -> dict:
        for block in response.content:
            if block.type == "tool_use":
                return {
                    "type": "function_call",
                    "name": block.name,
                    "arguments": block.input,
                }
            if block.type == "text":
                return {"type": "content", "content": block.text}
        return {"type": "content", "content": ""}


class AIClient:
    """AI client with Gemini primary, Claude fallback.

    Same interface as the old OpenAIClient — drop-in replacement.
    """

    def __init__(self):
        settings = get_settings()
        self._primary = None
        self._fallback = None
        self._primary_name = "gemini"
        self._fallback_name = "claude"

        if settings.GEMINI_API_KEY:
            self._primary = GeminiProvider()
        if settings.ANTHROPIC_API_KEY:
            self._fallback = ClaudeProvider()

        # If only one key is set, use it as primary
        if self._primary is None and self._fallback is not None:
            self._primary = self._fallback
            self._primary_name = "claude"
            self._fallback = None
            self._fallback_name = ""

        if self._primary is None:
            raise RuntimeError("No AI provider configured. Set GEMINI_API_KEY or ANTHROPIC_API_KEY.")

    async def chat_completion(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        try:
            return await self._primary.chat_completion(messages, tools)
        except Exception as e:
            if self._fallback is None:
                raise
            logger.warning("Primary AI (%s) failed, falling back to %s: %s", self._primary_name, self._fallback_name, e)
            return await self._fallback.chat_completion(messages, tools)

    async def stream_chat_completion(self, messages: list[dict], tools: list[dict] | None = None) -> AsyncGenerator[dict, None]:
        try:
            async for chunk in self._primary.stream_chat_completion(messages, tools):
                yield chunk
        except Exception as e:
            if self._fallback is None:
                raise
            logger.warning("Primary AI (%s) stream failed, falling back to %s: %s", self._primary_name, self._fallback_name, e)
            async for chunk in self._fallback.stream_chat_completion(messages, tools):
                yield chunk


# Backwards-compatible alias
OpenAIClient = AIClient
