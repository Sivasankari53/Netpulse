from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings
from app.db.models import UserRow
from app.logging_config import redact_sensitive_fields
from app.security import verify_password
from scripts.seed_users import seed_accounts


def test_invalid_and_tampered_tokens_return_401(client):
    invalid = client.post("/auth/login", json={"username": "admin", "password": "wrong-password"})
    assert invalid.status_code == 401
    token = jwt.encode({"sub": "admin", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)}, settings.jwt_secret_key, algorithm="HS256")
    tampered = client.get("/auth/me", headers={"Authorization": f"Bearer {token}x"})
    assert tampered.status_code == 401


def test_expired_and_inactive_accounts_return_401(client, db_session_factory):
    expired = jwt.encode({"sub": "admin", "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}, settings.jwt_secret_key, algorithm="HS256")
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
    token = client.post("/auth/login", json={"username": "viewer", "password": "viewer-pass-test"}).json()["access_token"]
    with db_session_factory() as session:
        user = session.query(UserRow).filter_by(username="viewer").one()
        user.is_active = False
        session.commit()
    assert client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_profile_never_exposes_password_hash(client, viewer_headers):
    profile = client.get("/auth/me", headers=viewer_headers)
    assert profile.status_code == 200
    assert "hashed_password" not in profile.json()


def test_request_id_validation_and_security_headers(client):
    response = client.get("/health", headers={"X-Request-ID": "invalid value with spaces"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] != "invalid value with spaces"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_redaction_masks_sensitive_exact_keys():
    event = {"token": "DEMO-DO-NOT-USE", "device_id": "RTR-TEST", "Authorization": "Bearer fake"}
    result = redact_sensitive_fields(None, "info", event)
    assert result["token"] == "***"
    assert result["Authorization"] == "***"
    assert result["device_id"] == "RTR-TEST"


def test_malformed_password_hash_fails_closed():
    assert verify_password("example-password", "not-an-argon-hash") is False


def test_demo_user_seed_is_idempotent_and_does_not_overwrite(client, db_session_factory):
    with db_session_factory() as session:
        session.query(UserRow).delete()
        session.commit()
        assert seed_accounts(session, "admin-password-long", "viewer-password-long") == (2, 0)
        session.commit()
        original_hash = session.query(UserRow).filter_by(username="admin").one().hashed_password
        assert seed_accounts(session, "replacement-password-long", "replacement-viewer-long") == (0, 2)
        session.commit()
        assert session.query(UserRow).filter_by(username="admin").one().hashed_password == original_hash
        assert session.query(UserRow).count() == 2