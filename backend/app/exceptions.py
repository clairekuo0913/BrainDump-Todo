from fastapi import HTTPException, status


class NotionAPIError(HTTPException):
    def __init__(self, detail: str = "Notion API error"):
        super().__init__(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)


class NotionNotConfiguredError(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Notion not configured. Please complete setup first.",
        )


class OpenAIError(HTTPException):
    def __init__(self, detail: str = "AI service error"):
        super().__init__(status_code=status.HTTP_502_BAD_GATEWAY, detail=detail)


class SyncConflictError(HTTPException):
    def __init__(self, detail: str = "Sync conflict detected"):
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)
