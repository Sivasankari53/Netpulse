from app.repositories.contracts import DeviceRepository


def create_offline_alert(repository: DeviceRepository, device_id: str) -> None:
    repository.save_alert(device_id, f"Device {device_id} changed from online to offline")