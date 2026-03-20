from datetime import datetime, timedelta
import httpx

CALENDAR_API_BASE = "https://www.googleapis.com/calendar/v3"


class CalendarService:
    async def _request(self, url: str, token: str, params: dict | None = None) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url,
                headers={"Authorization": f"Bearer {token}"},
                params=params,
            )
            response.raise_for_status()
            return response.json()

    async def get_today_events(self, google_token: str) -> list[dict]:
        """Get events for today."""
        now = datetime.utcnow()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat() + "Z"
        end = (now.replace(hour=23, minute=59, second=59, microsecond=0)).isoformat() + "Z"
        return await self._get_events(google_token, start, end)

    async def get_week_events(self, google_token: str) -> list[dict]:
        """Get events for the current week."""
        now = datetime.utcnow()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat() + "Z"
        end = (now + timedelta(days=7)).replace(hour=23, minute=59, second=59).isoformat() + "Z"
        return await self._get_events(google_token, start, end)

    async def _get_events(self, token: str, time_min: str, time_max: str) -> list[dict]:
        try:
            data = await self._request(
                f"{CALENDAR_API_BASE}/calendars/primary/events",
                token,
                params={
                    "timeMin": time_min,
                    "timeMax": time_max,
                    "singleEvents": "true",
                    "orderBy": "startTime",
                    "maxResults": "50",
                },
            )
            events = []
            for item in data.get("items", []):
                start = item.get("start", {})
                end = item.get("end", {})
                events.append({
                    "id": item.get("id", ""),
                    "title": item.get("summary", ""),
                    "start": start.get("dateTime", start.get("date", "")),
                    "end": end.get("dateTime", end.get("date", "")),
                    "all_day": "date" in start,
                })
            return events
        except httpx.HTTPStatusError:
            return []
