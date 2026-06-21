import time
from dataclasses import dataclass

from app.core.config import settings
from app.services.storage import read_json, write_json


@dataclass
class RateLimitResult:
    allowed: bool
    retry_after: int = 0


class FileRateLimiter:
    def check(self, key: str) -> RateLimitResult:
        now = int(time.time())
        window = settings.rate_limit_window_seconds
        limit = settings.rate_limit_requests
        data = read_json("rate_limit.json", {})

        attempts = [
            ts for ts in data.get(key, [])
            if now - int(ts) < window
        ]
        if len(attempts) >= limit:
            retry_after = window - (now - min(attempts))
            data[key] = attempts
            write_json("rate_limit.json", data)
            return RateLimitResult(False, max(retry_after, 1))

        attempts.append(now)
        data[key] = attempts
        write_json("rate_limit.json", data)
        return RateLimitResult(True)


rate_limiter = FileRateLimiter()
