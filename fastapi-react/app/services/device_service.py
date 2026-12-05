from app.events import create_offline_alert
from app.repositories.contracts import DeviceRepository
from app.repositories.device_repository import DeviceAlreadyExistsError, DeviceNotFoundError


class DeviceService:
    def __init__(self, repository: DeviceRepository):
        self.repository = repository

    def register(self, payload: dict):
        device_id = payload["device_id"]
        if self.repository.get_device(device_id) or self.repository.get_device_by_ip(payload["ip_address"]):
            raise DeviceAlreadyExistsError(device_id)
        return self.repository.add_device(payload)

    def list(self, **filters):
        return self.repository.list_devices(**filters)

    def get(self, device_id: str):
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def update_status(self, device_id: str, status: str):
        device = self.get(device_id)
        previous_status = device.status
        updated = self.repository.update_status(device_id, status)
        alert_created = previous_status == "online" and status == "offline"
        if alert_created:
            create_offline_alert(self.repository, device_id)
        return updated, alert_created