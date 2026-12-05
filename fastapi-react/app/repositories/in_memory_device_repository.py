from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class DeviceRecord:
    device_id: str
    name: str
    device_type: str
    ip_address: str
    status: str


@dataclass
class AlertRecord:
    id: int
    device_id: str
    message: str
    timestamp: datetime


class InMemoryDeviceRepository:
    def __init__(self):
        self.devices: dict[str, DeviceRecord] = {}
        self.alerts: list[AlertRecord] = []

    def add_device(self, values: dict) -> DeviceRecord:
        device = DeviceRecord(**values)
        self.devices[device.device_id] = device
        return self._copy_device(device)

    def list_devices(self, status=None, device_type=None, search=None, limit=None, offset=0):
        records = sorted(self.devices.values(), key=lambda row: row.device_id)
        if status:
            records = [row for row in records if row.status == status]
        if device_type:
            records = [row for row in records if row.device_type == device_type]
        if search:
            term = search.casefold()
            records = [row for row in records if term in row.name.casefold() or term in row.ip_address.casefold() or term in row.device_id.casefold()]
        return [self._copy_device(row) for row in records[offset:offset + limit if limit is not None else None]]

    def get_device(self, device_id: str) -> DeviceRecord | None:
        device = self.devices.get(device_id)
        return self._copy_device(device) if device else None

    def get_device_by_ip(self, ip_address: str) -> DeviceRecord | None:
        device = next((row for row in self.devices.values() if row.ip_address == ip_address), None)
        return self._copy_device(device) if device else None

    def update_status(self, device_id: str, status: str) -> DeviceRecord:
        self.devices[device_id].status = status
        return self._copy_device(self.devices[device_id])

    def save_alert(self, device_id: str, message: str) -> AlertRecord:
        alert = AlertRecord(len(self.alerts) + 1, device_id, message, datetime.now(timezone.utc))
        self.alerts.append(alert)
        return alert

    def list_alerts(self):
        return list(reversed(self.alerts))

    @staticmethod
    def _copy_device(device: DeviceRecord) -> DeviceRecord:
        return DeviceRecord(**device.__dict__)