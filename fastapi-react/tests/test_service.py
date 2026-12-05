import pytest

from app.repositories.device_repository import DeviceAlreadyExistsError, DeviceNotFoundError
from app.repositories.in_memory_device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


def sample(device_id="RTR-101", status="online"):
    return {"device_id": device_id, "name": "Branch Router", "device_type": "router", "ip_address": "192.168.10.1", "status": status}


def test_registration_and_domain_errors(service):
    assert service.register(sample()).device_id == "RTR-101"
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(sample())
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")


def test_only_online_to_offline_creates_one_alert(service):
    service.register(sample(status="offline"))
    assert service.repository.list_alerts() == []
    service.register({**sample("RTR-102"), "ip_address": "192.168.10.2"})
    service.update_status("RTR-102", "offline")
    service.update_status("RTR-102", "offline")
    assert len(service.repository.list_alerts()) == 1