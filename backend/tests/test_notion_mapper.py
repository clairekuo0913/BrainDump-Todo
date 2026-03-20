from __future__ import annotations

from app.services.notion_mapper import NotionMapper

FIELD_MAPPING = {
    "name": "Task Name",
    "gtd_type": "GTD Category",
    "status": "Status",
    "due_date": "Deadline",
    "project": "Project",
    "context": "Context",
    "notes": "Notes",
}


class TestToNotionProperties:
    def test_basic_task(self):
        mapper = NotionMapper(FIELD_MAPPING)
        result = mapper.to_notion_properties(
            {"title": "Buy groceries", "gtd_type": "next_action", "status": "not_started"}
        )
        assert result["Task Name"]["title"][0]["text"]["content"] == "Buy groceries"
        assert result["GTD Category"]["select"]["name"] == "next_action"
        assert result["Status"]["select"]["name"] == "not_started"

    def test_with_date(self):
        mapper = NotionMapper(FIELD_MAPPING)
        result = mapper.to_notion_properties({"title": "Meeting", "due_date": "2025-01-15"})
        assert result["Deadline"]["date"]["start"] == "2025-01-15"

    def test_with_rich_text_fields(self):
        mapper = NotionMapper(FIELD_MAPPING)
        result = mapper.to_notion_properties(
            {"title": "Code review", "project": "App v2", "context": "@computer", "notes": "Focus on auth"}
        )
        assert result["Project"]["rich_text"][0]["text"]["content"] == "App v2"
        assert result["Context"]["rich_text"][0]["text"]["content"] == "@computer"
        assert result["Notes"]["rich_text"][0]["text"]["content"] == "Focus on auth"

    def test_skips_empty_fields(self):
        mapper = NotionMapper(FIELD_MAPPING)
        result = mapper.to_notion_properties({"title": "Task", "due_date": None, "project": None})
        assert "Deadline" not in result
        assert "Project" not in result

    def test_skips_unmapped_fields(self):
        mapper = NotionMapper({"name": "Title"})
        result = mapper.to_notion_properties({"title": "Task", "gtd_type": "next_action"})
        assert "Title" in result
        assert len(result) == 1


class TestFromNotionPage:
    def test_basic_page(self):
        mapper = NotionMapper(FIELD_MAPPING)
        page = {
            "id": "page-123",
            "properties": {
                "Task Name": {"type": "title", "title": [{"plain_text": "Buy milk"}]},
                "GTD Category": {"type": "select", "select": {"name": "next_action"}},
                "Status": {"type": "select", "select": {"name": "not_started"}},
            },
        }
        result = mapper.from_notion_page(page)
        assert result["title"] == "Buy milk"
        assert result["gtd_type"] == "next_action"
        assert result["status"] == "not_started"
        assert result["notion_page_id"] == "page-123"

    def test_with_date(self):
        mapper = NotionMapper(FIELD_MAPPING)
        page = {
            "id": "page-456",
            "properties": {
                "Task Name": {"type": "title", "title": [{"plain_text": "Dentist"}]},
                "Deadline": {"type": "date", "date": {"start": "2025-02-01"}},
            },
        }
        result = mapper.from_notion_page(page)
        assert result["due_date"] == "2025-02-01"

    def test_with_rich_text(self):
        mapper = NotionMapper(FIELD_MAPPING)
        page = {
            "id": "page-789",
            "properties": {
                "Task Name": {"type": "title", "title": [{"plain_text": "Review PR"}]},
                "Context": {"type": "rich_text", "rich_text": [{"plain_text": "@computer"}]},
            },
        }
        result = mapper.from_notion_page(page)
        assert result["context"] == "@computer"

    def test_null_select(self):
        mapper = NotionMapper(FIELD_MAPPING)
        page = {
            "id": "page-000",
            "properties": {
                "Task Name": {"type": "title", "title": [{"plain_text": "Vague item"}]},
                "GTD Category": {"type": "select", "select": None},
            },
        }
        result = mapper.from_notion_page(page)
        assert result["gtd_type"] is None
