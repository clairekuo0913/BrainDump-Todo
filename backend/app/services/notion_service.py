import asyncio
import httpx
from typing import Any

NOTION_API_BASE = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


class NotionService:
    def __init__(self):
        self._semaphore = asyncio.Semaphore(3)

    def _headers(self, token: str) -> dict:
        return {
            "Authorization": f"Bearer {token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        }

    async def _request(self, method: str, url: str, token: str, **kwargs) -> dict:
        """Make a rate-limited request to Notion API with retry on 429."""
        async with self._semaphore:
            for attempt in range(5):
                async with httpx.AsyncClient() as client:
                    response = await client.request(
                        method, url, headers=self._headers(token), **kwargs
                    )
                    if response.status_code == 429:
                        retry_after = float(response.headers.get("Retry-After", 2 ** attempt))
                        await asyncio.sleep(retry_after)
                        continue
                    response.raise_for_status()
                    return response.json()
            raise Exception("Notion API rate limit exceeded after retries")

    async def list_databases(self, token: str) -> list[dict]:
        """List all databases the integration has access to."""
        data = await self._request(
            "POST",
            f"{NOTION_API_BASE}/search",
            token,
            json={"filter": {"value": "database", "property": "object"}},
        )
        return [
            {
                "id": db["id"],
                "title": db["title"][0]["plain_text"] if db.get("title") else "Untitled",
            }
            for db in data.get("results", [])
        ]

    async def query_database(
        self, token: str, database_id: str, filters: dict | None = None
    ) -> list[dict]:
        """Query pages from a database."""
        body: dict[str, Any] = {}
        if filters:
            body["filter"] = filters
        data = await self._request(
            "POST",
            f"{NOTION_API_BASE}/databases/{database_id}/query",
            token,
            json=body,
        )
        return data.get("results", [])

    async def create_page(
        self, token: str, database_id: str, properties: dict
    ) -> dict:
        """Create a new page in a database."""
        body = {
            "parent": {"database_id": database_id},
            "properties": properties,
        }
        return await self._request(
            "POST", f"{NOTION_API_BASE}/pages", token, json=body
        )

    async def update_page(self, token: str, page_id: str, properties: dict) -> dict:
        """Update a page's properties."""
        return await self._request(
            "PATCH",
            f"{NOTION_API_BASE}/pages/{page_id}",
            token,
            json={"properties": properties},
        )
