from typing import Any


class NotionMapper:
    """Maps between internal task format and Notion API property format."""

    def __init__(self, field_mapping: dict):
        """
        field_mapping: {"name": "Task Name", "gtd_type": "GTD Category", "status": "Status", ...}
        Internal keys -> user's Notion property names.
        """
        self.mapping = field_mapping
        self.reverse_mapping = {v: k for k, v in field_mapping.items() if v}

    def to_notion_properties(self, task: dict) -> dict:
        """Convert internal task dict to Notion API properties format."""
        properties: dict[str, Any] = {}

        # Title property (name)
        if "title" in task and self.mapping.get("name"):
            properties[self.mapping["name"]] = {
                "title": [{"text": {"content": task["title"]}}]
            }

        # Select properties (gtd_type, status)
        for field in ("gtd_type", "status"):
            if field in task and task[field] and self.mapping.get(field):
                properties[self.mapping[field]] = {
                    "select": {"name": task[field]}
                }

        # Date property (due_date)
        if "due_date" in task and task["due_date"] and self.mapping.get("due_date"):
            properties[self.mapping["due_date"]] = {
                "date": {"start": task["due_date"]}
            }

        # Rich text properties (project, context, notes)
        for field in ("project", "context", "notes"):
            if field in task and task[field] and self.mapping.get(field):
                properties[self.mapping[field]] = {
                    "rich_text": [{"text": {"content": task[field]}}]
                }

        return properties

    def from_notion_page(self, page: dict) -> dict:
        """Convert a Notion page to internal task format."""
        props = page.get("properties", {})
        task: dict[str, Any] = {
            "id": page["id"],
            "notion_page_id": page["id"],
        }

        for notion_name, internal_name in self.reverse_mapping.items():
            if notion_name not in props:
                continue

            prop = props[notion_name]
            prop_type = prop.get("type", "")

            if prop_type == "title":
                texts = prop.get("title", [])
                task[internal_name] = texts[0]["plain_text"] if texts else ""
                # Map "name" to "title" internally
                if internal_name == "name":
                    task["title"] = task.pop("name")

            elif prop_type == "select":
                sel = prop.get("select")
                task[internal_name] = sel["name"] if sel else None

            elif prop_type == "status":
                status = prop.get("status")
                task[internal_name] = status["name"] if status else None

            elif prop_type == "date":
                date = prop.get("date")
                task[internal_name] = date["start"] if date else None

            elif prop_type == "rich_text":
                texts = prop.get("rich_text", [])
                task[internal_name] = texts[0]["plain_text"] if texts else None

        return task
