"""
Shared fixtures for all backend tests.

Strategy:
- Patch the SQLAlchemy engine in the `database` module to an in-memory SQLite
  engine BEFORE the FastAPI app is imported.  This makes `init_db()` (called
  from the `on_startup` event) use the in-memory engine automatically.
- Override the FastAPI `get_db` dependency to use sessions bound to the same
  in-memory engine.
- Monkey-patch `main.UPLOAD_DIR` to a pytest tmp_path so no real /storage/
  directory is accessed.
- Set required environment variables before importing backend modules.
"""

import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ---------------------------------------------------------------------------
# Make backend importable without installing it as a package
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# ---------------------------------------------------------------------------
# Environment variables must be set BEFORE importing backend modules so that
# auth._secret_key() and login() can read them at module import time.
# ---------------------------------------------------------------------------
os.environ["APP_USERNAME"] = "testuser"
os.environ["APP_PASSWORD"] = "testpass"
os.environ["APP_SECRET_KEY"] = "testsecret"

# ---------------------------------------------------------------------------
# Patch `database` module engine BEFORE importing `main` so that `init_db()`
# uses the in-memory engine when TestClient triggers the startup event.
# ---------------------------------------------------------------------------
from sqlalchemy.pool import StaticPool  # noqa: E402
import database  # noqa: E402

# StaticPool ensures every SQLAlchemy checkout reuses the SAME underlying
# sqlite3 connection, so all sessions (including the one used by reset_db and
# the ones used by get_db) see exactly the same in-memory database.
TEST_DATABASE_URL = "sqlite:///:memory:"

_test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
_TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_test_engine)

# Replace the module-level engine and session factory so init_db() and any
# direct callers see the in-memory engine.
database.engine = _test_engine
database.SessionLocal = _TestSessionLocal


# ---------------------------------------------------------------------------
# Now import main (and transitively auth, models, schemas) — env vars and the
# patched engine are already in place.
# ---------------------------------------------------------------------------
from database import Base, get_db  # noqa: E402
import main as app_module  # noqa: E402


def _override_get_db():
    """Dependency override: yield a session bound to the in-memory engine."""
    db = _TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def reset_db():
    """
    Create all tables before each test and drop them after.
    This guarantees a clean, empty database for every test.
    """
    Base.metadata.create_all(bind=_test_engine)
    yield
    Base.metadata.drop_all(bind=_test_engine)


@pytest.fixture()
def tmp_upload_dir(tmp_path):
    """
    Redirect UPLOAD_DIR in main.py to a temporary directory so that file
    upload/download tests never touch /storage/uploads/.
    """
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    original = app_module.UPLOAD_DIR
    app_module.UPLOAD_DIR = upload_dir
    yield upload_dir
    app_module.UPLOAD_DIR = original


@pytest.fixture()
def client(tmp_upload_dir):
    """
    Unauthenticated TestClient with the DB and UPLOAD_DIR overrides applied.
    The startup event calls init_db() which now uses the patched in-memory
    engine, so no /storage path is needed.
    """
    from fastapi.testclient import TestClient

    app = app_module.app
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_headers(client):
    """
    Perform a real login against the test app and return the Authorization
    header dict so authenticated requests can be made easily.
    """
    resp = client.post(
        "/auth/login",
        json={"username": "testuser", "password": "testpass"},
    )
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
