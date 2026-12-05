import re
import time
import uuid

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.db.database import Base, engine
from app.db import models  # noqa: F401
from app.logging_config import configure_logging
from app.repositories.device_repository import DeviceAlreadyExistsError, DeviceNotFoundError
from app.routes import analytics, auth, devices

configure_logging()
logger = structlog.get_logger()
Base.metadata.create_all(bind=engine)

app = FastAPI(title="NetPulse API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)
app.include_router(auth.router)
app.include_router(devices.router)
app.include_router(analytics.router)

SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@app.middleware("http")
async def trace_request(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    supplied_id = request.headers.get("X-Request-ID", "")
    request_id = supplied_id if SAFE_REQUEST_ID.fullmatch(supplied_id) else uuid.uuid4().hex
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    except Exception as exc:
        logger.exception("request_failed", error_type=type(exc).__name__)
        response = JSONResponse(status_code=500, content={"detail": "Internal server error"})
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    finally:
        logger.info("request_completed", method=request.method, path=request.url.path, status_code=status_code, duration_ms=round((time.perf_counter() - started) * 1000, 2))
        structlog.contextvars.clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def duplicate_device_handler(request: Request, exc: DeviceAlreadyExistsError):
    logger.warning("device_request_rejected", error_type="DeviceAlreadyExistsError", device_id=exc.device_id)
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(DeviceNotFoundError)
async def missing_device_handler(request: Request, exc: DeviceNotFoundError):
    logger.warning("device_request_rejected", error_type="DeviceNotFoundError", device_id=exc.device_id)
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.get("/health")
def health():
    return {"status": "ok"}