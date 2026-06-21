import json
from pathlib import Path
from typing import Any

from app.core.config import settings


def data_path(filename: str) -> Path:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    return settings.data_dir / filename


def read_json(filename: str, default: dict[str, Any]) -> dict[str, Any]:
    path = data_path(filename)
    if not path.exists():
        return default.copy()
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default.copy()


def write_json(filename: str, payload: dict[str, Any]) -> None:
    path = data_path(filename)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
