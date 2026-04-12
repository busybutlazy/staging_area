import mimetypes
import os
import uuid
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

load_dotenv()

from auth import TOKEN_EXPIRE_SECONDS, create_access_token, verify_token
from database import get_db, init_db
from models import File, Message
from schemas import (
    FileListResponse,
    FileOut,
    LoginRequest,
    MessageCreateRequest,
    MessageListResponse,
    MessageOut,
    TokenResponse,
)

UPLOAD_DIR = Path("/storage/uploads")
MAX_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MB

app = FastAPI(title="STAGING_AREA API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    init_db()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


@app.get("/health")
def health():
    return {"status": "ok", "service": "backend"}


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


@app.post("/auth/login", response_model=TokenResponse)
def login(body: LoginRequest):
    expected_username = os.getenv("APP_USERNAME")
    expected_password = os.getenv("APP_PASSWORD")

    if not expected_username or not expected_password:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Server auth not configured. Set APP_USERNAME and APP_PASSWORD.",
        )

    if body.username != expected_username or body.password != expected_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(body.username)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=TOKEN_EXPIRE_SECONDS,
    )


# ---------------------------------------------------------------------------
# Messages
# ---------------------------------------------------------------------------


@app.get("/messages", response_model=MessageListResponse)
def list_messages(
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    rows = db.query(Message).order_by(Message.created_at.asc()).all()
    return MessageListResponse(messages=[MessageOut.from_orm(r) for r in rows])


@app.post("/messages", response_model=MessageOut, status_code=status.HTTP_201_CREATED)
def create_message(
    body: MessageCreateRequest,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    if not body.content or not body.content.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="content must not be empty",
        )

    msg = Message(content=body.content.strip())
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return MessageOut.from_orm(msg)


@app.delete("/messages/{message_id}")
def delete_message(
    message_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    msg = db.get(Message, message_id)
    if msg is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="message not found",
        )
    db.delete(msg)
    db.commit()
    return {"detail": "message deleted"}


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------


@app.get("/files", response_model=FileListResponse)
def list_files(
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    rows = db.query(File).order_by(File.created_at.asc()).all()
    return FileListResponse(files=[FileOut.from_orm(r) for r in rows])


@app.post("/files", response_model=FileOut, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    content = await file.read()
    size = len(content)

    if size > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File exceeds 50 MB limit",
        )

    original_filename = file.filename or "unknown"
    suffix = Path(original_filename).suffix
    stored_filename = f"{uuid.uuid4()}{suffix}"
    dest_path = UPLOAD_DIR / stored_filename

    dest_path.write_bytes(content)

    mime_type, _ = mimetypes.guess_type(original_filename)
    if not mime_type:
        mime_type = "application/octet-stream"

    record = File(
        filename=stored_filename,
        original_filename=original_filename,
        size_bytes=size,
        mime_type=mime_type,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return FileOut.from_orm(record)


@app.get("/files/{file_id}/download")
def download_file(
    file_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    record = db.get(File, file_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="file not found",
        )

    disk_path = UPLOAD_DIR / record.filename
    if not disk_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="file missing from disk",
        )

    return FileResponse(
        path=str(disk_path),
        media_type=record.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{record.original_filename}"'
        },
    )


@app.delete("/files/{file_id}")
def delete_file(
    file_id: int,
    db: Session = Depends(get_db),
    _: str = Depends(verify_token),
):
    record = db.get(File, file_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="file not found",
        )

    disk_path = UPLOAD_DIR / record.filename
    if disk_path.exists():
        disk_path.unlink()

    db.delete(record)
    db.commit()
    return {"detail": "file deleted"}
