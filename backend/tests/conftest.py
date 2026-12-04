import os

os.environ["INFERENCE_MODE"] = "hf"  # tests mock models; a local-mode .env must not leak in

import os

# Ensure tests use an in-memory SQLite database without requiring local PostgreSQL
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from app.core.config import get_settings

get_settings.cache_clear()

import importlib

import pytest


def pytest_configure(config):
    config.addinivalue_line("markers", "requires_kb: integration test; set RUN_KB_TESTS=1 to run it")


def _knowledge_base_ready() -> bool:
    if os.environ.get("RUN_KB_TESTS") != "1":
        return False
    try:
        importlib.import_module("chromadb")  # installed is not enough: OS policy can block it
    except ImportError:
        return False
    return True


def pytest_collection_modifyitems(config, items):
    """These need chromadb, an ingested knowledge base and working hosted models."""
    if _knowledge_base_ready():
        return
    skip = pytest.mark.skip(reason="integration test: needs chromadb, ingested books and model access")
    for item in items:
        if "requires_kb" in item.keywords:
            item.add_marker(skip)


from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_db, get_db_session
from app.core.security import create_access_token, hash_password
from app.db.database import Base
from app.main import app
from app.models.user import User

# In-memory SQLite with StaticPool so all connections share the same memory database
TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Create all database tables once for the test session and drop them at completion."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session():
    """Provide an isolated database session per test with automatic cleanup."""
    connection = test_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


def _override_db(db_session: Session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_db_session] = override_get_db


@pytest.fixture
def anon_client(db_session: Session):
    """TestClient with no credentials (for 401 / public-route tests)."""
    _override_db(db_session)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def client(db_session: Session):
    """TestClient authenticated as a seeded default user (protected routes need a JWT)."""
    _override_db(db_session)
    user = User(phone="9000000001", hashed_password=hash_password("defaultpass123"))
    db_session.add(user)
    db_session.commit()
    token = create_access_token(subject=str(user.id))
    with TestClient(app, headers={"Authorization": f"Bearer {token}"}) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db_session: Session) -> dict:
    """Fixture that seeds an active test user and returns user info + auth headers."""
    phone = "9876543210"
    user = User(phone=phone, hashed_password=hash_password("securepassword123"))
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    token = create_access_token(subject=str(user.id))
    headers = {"Authorization": f"Bearer {token}"}

    return {"user": user, "token": token, "headers": headers, "phone": phone}
