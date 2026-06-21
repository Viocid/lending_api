import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.endpoints import router
from app.core.config import settings

settings.data_dir.mkdir(parents=True, exist_ok=True)
settings.log_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format=settings.logging_format,
    datefmt=settings.logging_dt_format,
    handlers=[
        logging.FileHandler(settings.log_dir / "app.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
request_logger = logging.getLogger("request")
request_handler = logging.FileHandler(
    settings.log_dir / "requests.log",
    encoding="utf-8",
)
request_handler.setFormatter(logging.Formatter(settings.logging_format))
request_logger.addHandler(request_handler)
request_logger.setLevel(logging.INFO)

app = FastAPI(
    title=settings.app_title,
    description=settings.app_description,
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started_at = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
    finally:
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        client = request.client.host if request.client else "unknown"
        request_logger.info(
            "%s %s %s %s %.2fms",
            client,
            request.method,
            request.url.path,
            status_code,
            duration_ms,
        )
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logging.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )

app.include_router(router)
