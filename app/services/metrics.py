from datetime import datetime
from app.services.storage import read_json, write_json


DEFAULT_METRICS = {
    "total_requests": 0,
    "successful_contacts": 0,
    "failed_contacts": 0,
    "rate_limited": 0,
    "ai_fallbacks": 0,
    "last_contact_at": None,
}


def get_metrics() -> dict:
    return read_json("metrics.json", DEFAULT_METRICS)


def increment_metric(name: str, last_contact_at: datetime | None = None) -> None:
    metrics = get_metrics()
    metrics[name] = metrics.get(name, 0) + 1
    if last_contact_at is not None:
        metrics["last_contact_at"] = last_contact_at.isoformat()
    write_json("metrics.json", metrics)
