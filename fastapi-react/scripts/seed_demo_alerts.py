import argparse
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select

from app.db.database import Base, SessionLocal, engine
from app.db.models import AlertRow, DeviceRow


DEMO_ALERTS = [
    ("RTR-601", "DEMO: Simulated packet loss threshold exceeded"),
    ("RTR-601", "DEMO: Simulated interface latency elevated"),
    ("RTR-601", "DEMO: Simulated monitoring check recovered"),
    ("SW-601", "DEMO: Simulated access-port utilization elevated"),
]


def backup_database() -> Path | None:
    database_path = Path(engine.url.database or "netpulse.db").resolve()
    if not database_path.exists():
        return None
    backup_path = database_path.with_name(f"{database_path.name}.{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.bak")
    with sqlite3.connect(database_path) as source, sqlite3.connect(backup_path) as target:
        source.backup(target)
    return backup_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove only marked NetPulse demo alerts.")
    parser.add_argument("--remove", action="store_true", help="Remove only alerts whose message begins DEMO:")
    args = parser.parse_args()
    backup_path = backup_database()
    Base.metadata.create_all(bind=engine)
    changed = 0
    with SessionLocal() as session:
        if args.remove:
            changed = len(session.scalars(select(AlertRow).where(AlertRow.message.like("DEMO:%"))).all())
            session.query(AlertRow).filter(AlertRow.message.like("DEMO:%")).delete(synchronize_session=False)
        else:
            for device_id, message in DEMO_ALERTS:
                if session.get(DeviceRow, device_id) is None:
                    raise SystemExit(f"Required device {device_id} is missing; run the device seed first.")
                existing = session.scalar(select(AlertRow.id).where(AlertRow.device_id == device_id, AlertRow.message == message))
                if existing is None:
                    session.add(AlertRow(device_id=device_id, message=message))
                    changed += 1
        session.commit()
        total_demo = session.scalar(select(func.count(AlertRow.id)).where(AlertRow.message.like("DEMO:%")))
    verb = "removed" if args.remove else "inserted"
    backup_label = str(backup_path) if backup_path else "not needed (new database)"
    print(f"Demo alert seed complete: {verb}={changed}, demo_total={total_demo}, backup={backup_label}")


if __name__ == "__main__":
    main()