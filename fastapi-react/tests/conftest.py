import os

os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-with-at-least-thirty-two-characters")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import models
from app.db.database import Base, get_session
from app.db.models import UserRow
from app.main import app
from app.security import hash_password


@pytest.fixture
def db_session_factory():
    test_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    testing_session = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(test_engine)
    yield testing_session
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture
def client(db_session_factory):
    testing_session = db_session_factory

    def override_session():
        session = testing_session()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_session
    with testing_session() as session:
        session.add_all([
            UserRow(username="admin", hashed_password=hash_password("admin-pass-test"), role="admin"),
            UserRow(username="viewer", hashed_password=hash_password("viewer-pass-test"), role="viewer"),
        ])
        session.commit()
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def admin_headers(client):
    response = client.post("/auth/login", json={"username": "admin", "password": "admin-pass-test"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def viewer_headers(client):
    response = client.post("/auth/login", json={"username": "viewer", "password": "viewer-pass-test"})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}