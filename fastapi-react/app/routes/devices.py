import structlog
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_admin
from app.db.database import get_session
from app.db.models import AlertRow, DeviceRow, UserRow
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary, DeviceType, StatusUpdate
from app.repositories.device_repository import DeviceAlreadyExistsError, SQLAlchemyDeviceRepository
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter(tags=["devices"])
logger = structlog.get_logger()


def service_for(session: Session) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


@router.post("/devices", response_model=DeviceResponse, status_code=201, responses={409: {"description": "Device ID or IP already registered"}})
def register_device(payload: DeviceCreate, session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(require_admin)):
    logger.info("device_registration_requested", device_id=payload.device_id)
    try:
        device = service_for(session).register(payload.model_dump())
    except DeviceAlreadyExistsError:
        raise
    logger.info("device_registered", device_id=device.device_id)
    return device


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: str | None = Query(default=None, max_length=100),
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session, scope="function"),
    _: UserRow = Depends(get_current_user),
):
    if offset and limit is None:
        limit = 25
    return service_for(session).list(
        status=status.value if status else None,
        device_type=device_type.value if device_type else None,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/devices/summary", response_model=DeviceSummary)
def device_summary(session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(get_current_user)):
    rows = session.execute(select(DeviceRow.status, func.count()).group_by(DeviceRow.status)).all()
    counts = dict(rows)
    types = session.scalars(select(DeviceRow.device_type).distinct().order_by(DeviceRow.device_type)).all()
    return DeviceSummary(
        total_devices=sum(counts.values()),
        online_count=counts.get("online", 0),
        offline_count=counts.get("offline", 0),
        device_types=types,
    )


@router.get("/devices/{device_id}/probe")
async def probe_device(device_id: str, session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(get_current_user)):
    service_for(session).get(device_id)
    return await simulate_device_probe(device_id)


@router.get("/devices/{device_id}", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
def get_device(device_id: str, session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(get_current_user)):
    return service_for(session).get(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse, responses={404: {"description": "Device not found"}})
def update_device_status(device_id: str, payload: StatusUpdate, session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(require_admin)):
    device, alert_created = service_for(session).update_status(device_id, payload.status.value)
    logger.info("device_status_changed", device_id=device_id, status=device.status)
    if alert_created:
        logger.info("offline_alert_created", device_id=device_id)
    return device


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(get_current_user)):
    return SQLAlchemyDeviceRepository(session).list_alerts()