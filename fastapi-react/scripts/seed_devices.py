from app.db.database import Base, SessionLocal, engine
from app.db.models import DeviceRow
from app.repositories.device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService


DEVICES = [
    ("RTR-601", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("RTR-602", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("RTR-603", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("RTR-604", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("RTR-605", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("SW-601", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("SW-602", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("SW-603", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("SW-604", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("SW-605", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("SRV-601", "App-Server-01", "server", "172.16.60.31", "online"),
    ("SRV-602", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("SRV-603", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("SRV-604", "File-Server-04", "server", "172.16.60.34", "online"),
    ("SRV-605", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    inserted = 0
    skipped = 0
    with SessionLocal() as session:
        service = DeviceService(SQLAlchemyDeviceRepository(session))
        for device_id, name, device_type, ip_address, status in DEVICES:
            existing = session.get(DeviceRow, device_id)
            ip_in_use = session.query(DeviceRow.device_id).filter_by(ip_address=ip_address).first()
            if existing or ip_in_use:
                skipped += 1
                continue
            service.register({
                "device_id": device_id,
                "name": name,
                "device_type": device_type,
                "ip_address": ip_address,
                "status": status,
            })
            inserted += 1
        session.commit()
        total = session.query(DeviceRow).count()
    print(f"Seed complete: inserted={inserted}, skipped={skipped}, total={total}")


if __name__ == "__main__":
    main()