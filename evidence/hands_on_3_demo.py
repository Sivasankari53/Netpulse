from datetime import datetime

import uvicorn
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db import models
from app.db.database import Base, engine, get_session
from app.models import DeviceCreate, DeviceResponse, DeviceSummary, StatusUpdate
from app.repositories.device_repository import DeviceAlreadyExistsError, DeviceNotFoundError, SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


class H3AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    device_id: str
    message: str
    timestamp: datetime


Base.metadata.create_all(bind=engine)
app = FastAPI(title="NetPulse Hands-on 3 Evidence API", version="1.0.0")


def service_for(session: Session) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


@app.post("/devices", response_model=DeviceResponse, status_code=201)
def register_device(payload: DeviceCreate, session: Session = Depends(get_session, scope="function")):
    return service_for(session).register(payload.model_dump())


@app.get("/devices", response_model=list[DeviceResponse])
def list_devices(session: Session = Depends(get_session, scope="function")):
    return service_for(session).list()


@app.get("/devices/summary", response_model=DeviceSummary)
def device_summary(session: Session = Depends(get_session, scope="function")):
    devices = service_for(session).list()
    statuses = [device.status for device in devices]
    return DeviceSummary(
        total_devices=len(devices),
        online_count=statuses.count("online"),
        offline_count=statuses.count("offline"),
        device_types=sorted({device.device_type for device in devices}),
    )


@app.get("/devices/{device_id}/probe")
async def probe_device(device_id: str, session: Session = Depends(get_session, scope="function")):
    service_for(session).get(device_id)
    return await simulate_device_probe(device_id)


@app.get("/devices/{device_id}", response_model=DeviceResponse)
def get_device(device_id: str, session: Session = Depends(get_session, scope="function")):
    return service_for(session).get(device_id)


@app.patch("/devices/{device_id}/status", response_model=DeviceResponse)
def update_status(device_id: str, payload: StatusUpdate, session: Session = Depends(get_session, scope="function")):
    device, _ = service_for(session).update_status(device_id, payload.status.value)
    return device


@app.get("/alerts", response_model=list[H3AlertResponse])
def list_alerts(session: Session = Depends(get_session, scope="function")):
    return SQLAlchemyDeviceRepository(session).list_alerts()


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
    uvicorn.run("evidence.hands_on_3_demo:app", host="127.0.0.1", port=8013)
