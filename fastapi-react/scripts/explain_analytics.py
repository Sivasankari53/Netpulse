from sqlalchemy import func, select

from app.db.database import SessionLocal, engine
from app.db.models import AlertRow, DeviceRow


def main() -> None:
    queries = {
        "device counts by type/status": select(
            DeviceRow.device_type,
            DeviceRow.status,
            func.count(DeviceRow.device_id),
        ).group_by(DeviceRow.device_type, DeviceRow.status),
        "alerts per device including zero-alert devices": select(
            DeviceRow.device_id,
            func.count(AlertRow.id),
        ).outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id).group_by(DeviceRow.device_id),
    }
    with SessionLocal() as session:
        for label, query in queries.items():
            compiled = query.compile(engine, compile_kwargs={"literal_binds": True})
            print(f"\n{label}\n{compiled}")
            for row in session.connection().exec_driver_sql(f"EXPLAIN QUERY PLAN {compiled}"):
                print(row)


if __name__ == "__main__":
    main()