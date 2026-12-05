from fastapi import APIRouter, Depends
from sqlalchemy import Integer, and_, func, or_, select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.database import get_session
from app.db.models import AlertRow, DeviceRow, UserRow
from app.models import AnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/devices", response_model=AnalyticsResponse)
def device_analytics(session: Session = Depends(get_session, scope="function"), _: UserRow = Depends(get_current_user)):
    grouped_types = session.execute(
        select(
            DeviceRow.device_type,
            func.count(DeviceRow.device_id).label("count"),
            func.sum((DeviceRow.status == "online").cast(Integer)).label("online"),
            func.sum((DeviceRow.status == "offline").cast(Integer)).label("offline"),
        )
        .where(
            or_(DeviceRow.status == "online", DeviceRow.status == "offline"),
            and_(DeviceRow.device_type.in_(("router", "switch", "server"))),
        )
        .group_by(DeviceRow.device_type).order_by(DeviceRow.device_type)
    ).all()
    grouped_status = session.execute(
        select(DeviceRow.status, func.count(DeviceRow.device_id).label("count"))
        .group_by(DeviceRow.status).order_by(DeviceRow.status)
    ).all()
    per_device = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
    ).all()
    repeated = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .having(func.count(AlertRow.id) > 1)
        .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
    ).all()
    latest_per_device = select(AlertRow.device_id, func.max(AlertRow.id).label("latest_id")).group_by(AlertRow.device_id).subquery()
    latest = session.execute(
        select(AlertRow.id, AlertRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
        .join(latest_per_device, AlertRow.id == latest_per_device.c.latest_id)
        .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
        .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc()).limit(10)
    ).all()
    total = session.scalar(select(func.count(DeviceRow.device_id))) or 0
    alert_total = session.scalar(select(func.count(AlertRow.id))) or 0
    status_counts = {row.status: row.count for row in grouped_status}
    return AnalyticsResponse(
        total_devices=total,
        online_count=status_counts.get("online", 0),
        offline_count=status_counts.get("offline", 0),
        devices_by_type=[{"device_type": row.device_type, "count": row.count, "online": row.online or 0, "offline": row.offline or 0} for row in grouped_types],
        devices_by_status=[{"status": row.status, "count": row.count} for row in grouped_status],
        total_alerts=alert_total,
        alerts_per_device=[{"device_id": row.device_id, "name": row.name, "alert_count": row.alert_count} for row in per_device],
        repeated_alert_devices=[{"device_id": row.device_id, "name": row.name, "alert_count": row.alert_count} for row in repeated],
        latest_alerts=[{"id": row.id, "device_id": row.device_id, "name": row.name, "message": row.message, "timestamp": row.timestamp.isoformat()} for row in latest],
    )