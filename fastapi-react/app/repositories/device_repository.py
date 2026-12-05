from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str):
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str):
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' was not found")


class SQLAlchemyDeviceRepository:
    def __init__(self, session: Session):
        self.session = session

    def add_device(self, values: dict) -> DeviceRow:
        row = DeviceRow(**values)
        self.session.add(row)
        self.session.flush()
        return row

    def list_devices(self, status=None, device_type=None, search=None, limit=None, offset=0):
        query = select(DeviceRow)
        if status:
            query = query.where(DeviceRow.status == status)
        if device_type:
            query = query.where(DeviceRow.device_type == device_type)
        if search:
            term = f"%{search}%"
            query = query.where(
                or_(
                    DeviceRow.name.ilike(term),
                    DeviceRow.ip_address.ilike(term),
                    DeviceRow.device_id.ilike(term),
                )
            )
        query = query.order_by(DeviceRow.device_id)
        if limit is not None:
            query = query.limit(limit)
        if offset:
            query = query.offset(offset)
        return list(self.session.scalars(query))

    def get_device(self, device_id: str) -> DeviceRow | None:
        return self.session.get(DeviceRow, device_id)

    def get_device_by_ip(self, ip_address: str) -> DeviceRow | None:
        return self.session.scalar(select(DeviceRow).where(DeviceRow.ip_address == ip_address))

    def update_status(self, device_id: str, status: str) -> DeviceRow:
        device = self.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        device.status = status
        self.session.flush()
        return device

    def save_alert(self, device_id: str, message: str) -> AlertRow:
        alert = AlertRow(device_id=device_id, message=message)
        self.session.add(alert)
        self.session.flush()
        return alert

    def list_alerts(self):
        return list(self.session.scalars(select(AlertRow).order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())))

    def count_alerts_for_device(self, device_id: str) -> int:
        return self.session.scalar(select(func.count(AlertRow.id)).where(AlertRow.device_id == device_id)) or 0