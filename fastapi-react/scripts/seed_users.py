import os

from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


def seed_accounts(session, admin_password: str, viewer_password: str) -> tuple[int, int]:
    accounts = [("admin", admin_password, "admin"), ("viewer", viewer_password, "viewer")]
    for username, password, _ in accounts:
        if len(password) < 12:
            raise SystemExit(f"Set {('DEMO_ADMIN_PASSWORD' if username == 'admin' else 'DEMO_VIEWER_PASSWORD')} to a local password of at least 12 characters.")
    inserted = 0
    skipped = 0
    for username, password, role in accounts:
        existing = session.query(UserRow).filter_by(username=username).first()
        if existing:
            skipped += 1
            continue
        session.add(UserRow(username=username, hashed_password=hash_password(password), role=role, is_active=True))
        inserted += 1
    return inserted, skipped


def main() -> None:
    Base.metadata.create_all(bind=engine)
    admin_password = os.getenv("DEMO_ADMIN_PASSWORD", "")
    viewer_password = os.getenv("DEMO_VIEWER_PASSWORD", "")
    with SessionLocal() as session:
        inserted, skipped = seed_accounts(session, admin_password, viewer_password)
        session.commit()
    print(f"User seed complete: inserted={inserted}, skipped={skipped}")


if __name__ == "__main__":
    main()