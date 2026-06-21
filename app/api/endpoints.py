from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.schemas.contact import (
    ContactCreate,
    ContactResponse,
    MetricsResponse,
)
from app.services.contact import contact_service
from app.services.metrics import get_metrics, increment_metric
from app.services.rate_limiter import rate_limiter

router = APIRouter(prefix="/api", tags=["Landing API"])


@router.get("/health")
async def health_check():
    return {"status": "ok", "service": settings.app_title}


@router.get("/metrics", response_model=MetricsResponse)
async def metrics():
    return MetricsResponse(**get_metrics())


@router.post("/contact", response_model=ContactResponse, status_code=201)
async def create_contact(
    contact: ContactCreate,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    client_ip = request.client.host if request.client else "unknown"
    increment_metric("total_requests")
    limit = rate_limiter.check(client_ip)
    if not limit.allowed:
        increment_metric("rate_limited")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(limit.retry_after)},
        )
    try:
        return await contact_service.process(contact, client_ip, session)
    except Exception:
        increment_metric("failed_contacts")
        raise
