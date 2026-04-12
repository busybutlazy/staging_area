import os
import secrets
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

APP_USERNAME = os.getenv("APP_USERNAME")
APP_PASSWORD = os.getenv("APP_PASSWORD")

if not APP_USERNAME or not APP_PASSWORD:
    print("WARNING: APP_USERNAME or APP_PASSWORD is not set. Auth will not work correctly.")

DB_PATH = "/storage/staging_area.db"
UPLOAD_DIR = "/storage/uploads"
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
TOKEN_TTL_HOURS = 24

# ---------------------------------------------------------------------------
# In-memory session store
# ---------------------------------------------------------------------------

sessions: dict[str, datetime] = {}  # token -> expiry


def _purge_expired_sessions() -> None:
    now = datetime.utcnow()
    expired = [t for t, exp in sessions.items() if exp < now]
    for t in expired:
        del sessions[t]


# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_db()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL UNIQUE,
                size_bytes INTEGER NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Startup
# ---------------------------------------------------------------------------

os.makedirs(UPLOAD_DIR, exist_ok=True)
init_db()

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

app = FastAPI(title="STAGING_AREA API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Auth dependency
# ---------------------------------------------------------------------------

def get_current_user(request: Request) -> str:
    _purge_expired_sessions()
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    token = auth_header.removeprefix("Bearer ").strip()
    expiry = sessions.get(token)
    if expiry is None or expiry < datetime.utcnow():
        if token in sessions:
            del sessions[token]
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    return token


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class LoginRequest(BaseModel):
    username: str
    password: str


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)


# ---------------------------------------------------------------------------
# Auth routes
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok", "service": "backend"}


@app.post("/auth/login")
def login(body: LoginRequest):
    if body.username != APP_USERNAME or body.password != APP_PASSWORD:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    _purge_expired_sessions()
    token = secrets.token_hex(32)
    sessions[token] = datetime.utcnow() + timedelta(hours=TOKEN_TTL_HOURS)
    return {"token": token}


@app.post("/auth/logout")
def logout(token: str = Depends(get_current_user)):
    sessions.pop(token, None)
    return {"message": "logged out"}


# ---------------------------------------------------------------------------
# Message routes
# ---------------------------------------------------------------------------

@app.get("/messages")
def list_messages(token: str = Depends(get_current_user)):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT id, content, created_at FROM messages ORDER BY created_at ASC"
        ).fetchall()
    finally:
        conn.close()
    return {
        "messages": [
            {
                "id": r["id"],
                "content": r["content"],
                "created_at": _to_iso(r["created_at"]),
            }
            for r in rows
        ]
    }


@app.post("/messages", status_code=status.HTTP_201_CREATED)
def create_message(body: MessageCreate, token: str = Depends(get_current_user)):
    now = datetime.utcnow()
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO messages (content, created_at) VALUES (?, ?)",
            (body.content, now.strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        row_id = cur.lastrowid
    finally:
        conn.close()
    return {
        "id": row_id,
        "content": body.content,
        "created_at": now.isoformat() + "Z",
    }


@app.delete("/messages/{message_id}")
def delete_message(message_id: int, token: str = Depends(get_current_user)):
    conn = get_db()
    try:
        row = conn.execute("SELECT id FROM messages WHERE id = ?", (message_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        conn.execute("DELETE FROM messages WHERE id = ?", (message_id,))
        conn.commit()
    finally:
        conn.close()
    return {"message": "deleted"}


# ---------------------------------------------------------------------------
# File routes
# ---------------------------------------------------------------------------

def _sanitize_filename(name: str) -> str:
    name = name.replace("/", "_").replace("\\", "_").replace("..", "_")
    name = Path(name).name  # strip any remaining directory components
    return name or "upload"


def _to_iso(dt_str: str) -> str:
    """Convert SQLite DATETIME string to ISO 8601 with Z suffix."""
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
        return dt.isoformat() + "Z"
    except Exception:
        return dt_str


@app.get("/files")
def list_files(token: str = Depends(get_current_user)):
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT id, original_filename, stored_filename, size_bytes, created_at FROM files ORDER BY created_at DESC"
        ).fetchall()
    finally:
        conn.close()
    return {
        "files": [
            {
                "id": r["id"],
                "original_filename": r["original_filename"],
                "stored_filename": r["stored_filename"],
                "size_bytes": r["size_bytes"],
                "created_at": _to_iso(r["created_at"]),
            }
            for r in rows
        ]
    }


@app.post("/files/upload", status_code=status.HTTP_201_CREATED)
async def upload_file(file: UploadFile = File(...), token: str = Depends(get_current_user)):
    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large (max 50 MB)")

    original_name = file.filename or "upload"
    sanitized = _sanitize_filename(original_name)
    stored_name = f"{uuid.uuid4().hex[:8]}_{sanitized}"
    dest_path = os.path.join(UPLOAD_DIR, stored_name)

    with open(dest_path, "wb") as f:
        f.write(contents)

    now = datetime.utcnow()
    conn = get_db()
    try:
        cur = conn.execute(
            "INSERT INTO files (original_filename, stored_filename, size_bytes, created_at) VALUES (?, ?, ?, ?)",
            (original_name, stored_name, len(contents), now.strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
        row_id = cur.lastrowid
    finally:
        conn.close()

    return {
        "id": row_id,
        "original_filename": original_name,
        "stored_filename": stored_name,
        "size_bytes": len(contents),
        "created_at": now.isoformat() + "Z",
    }


@app.get("/files/{file_id}/download")
def download_file(file_id: int, token: str = Depends(get_current_user)):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT original_filename, stored_filename FROM files WHERE id = ?", (file_id,)
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    file_path = os.path.join(UPLOAD_DIR, row["stored_filename"])
    if not os.path.exists(file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    return FileResponse(
        path=file_path,
        filename=row["original_filename"],
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{row["original_filename"]}"'},
    )


@app.delete("/files/{file_id}")
def delete_file(file_id: int, token: str = Depends(get_current_user)):
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT stored_filename FROM files WHERE id = ?", (file_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

        conn.execute("DELETE FROM files WHERE id = ?", (file_id,))
        conn.commit()
    finally:
        conn.close()

    file_path = os.path.join(UPLOAD_DIR, row["stored_filename"])
    if os.path.exists(file_path):
        os.remove(file_path)

    return {"message": "deleted"}
