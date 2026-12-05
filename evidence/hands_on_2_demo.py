from datetime import datetime

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.models import DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.repositories.device_repository import DeviceAlreadyExistsError, DeviceNotFoundError
from app.repositories.in_memory_device_repository import InMemoryDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


class H2AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    device_id: str
    message: str
    timestamp: datetime


repository = InMemoryDeviceRepository()
service = DeviceService(repository)
app = FastAPI(title="NetPulse Hands-on 2 Evidence API", version="1.0.0")


@app.post("/devices", response_model=DeviceResponse, status_code=201)
def register_device(payload: DeviceCreate):
    return service.register(payload.model_dump())


@app.get("/devices", response_model=list[DeviceResponse])
def list_devices():
    return service.list()


@app.get("/devices/summary", response_model=DeviceSummary)
def device_summary():
    devices = service.list()
    statuses = [device.status for device in devices]
    return DeviceSummary(
        total_devices=len(devices),
        online_count=statuses.count("online"),
        offline_count=statuses.count("offline"),
        device_types=sorted({device.device_type for device in devices}),
    )


@app.get("/devices/{device_id}/probe")
async def probe_device(device_id: str):
    service.get(device_id)
    return await simulate_device_probe(device_id)


@app.get("/devices/{device_id}", response_model=DeviceResponse)
def get_device(device_id: str):
    return service.get(device_id)


@app.patch("/devices/{device_id}/status", response_model=DeviceResponse)
def update_status(device_id: str, payload: StatusUpdate):
    device, _ = service.update_status(device_id, payload.status.value)
    return device


@app.get("/alerts", response_model=list[H2AlertResponse])
def list_alerts():
    return [H2AlertResponse.model_validate(alert) for alert in repository.list_alerts()]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(DeviceAlreadyExistsError)
def duplicate_device_handler(request, exc: DeviceAlreadyExistsError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
def missing_device_handler(request, exc: DeviceNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


if __name__ == "__main__":
    uvicorn.run("evidence.hands_on_2_demo:app", host="127.0.0.1", port=8012)
