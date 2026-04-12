from datetime import datetime

from pydantic import BaseModel


# --- Auth ---

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 86400


# --- Messages ---

class MessageOut(BaseModel):
    id: int
    content: str
    created_at: str  # ISO 8601 string

    @classmethod
    def from_orm(cls, obj) -> "MessageOut":
        return cls(
            id=obj.id,
            content=obj.content,
            created_at=_fmt_dt(obj.created_at),
        )


class MessageListResponse(BaseModel):
    messages: list[MessageOut]


class MessageCreateRequest(BaseModel):
    content: str


# --- Files ---

class FileOut(BaseModel):
    id: int
    filename: str
    original_filename: str
    size_bytes: int
    mime_type: str
    created_at: str  # ISO 8601 string

    @classmethod
    def from_orm(cls, obj) -> "FileOut":
        return cls(
            id=obj.id,
            filename=obj.filename,
            original_filename=obj.original_filename,
            size_bytes=obj.size_bytes,
            mime_type=obj.mime_type,
            created_at=_fmt_dt(obj.created_at),
        )


class FileListResponse(BaseModel):
    files: list[FileOut]


# --- Helpers ---

def _fmt_dt(dt: datetime) -> str:
    """Return a UTC ISO 8601 string without microseconds."""
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
