from collections import deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from fastapi import HTTPException, Request, status
from app.config import settings

try:
    from redis import Redis
except ImportError:
    Redis = None


class InMemoryRateLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window = timedelta(seconds=window_seconds)
        self._attempts: dict[str, deque[datetime]] = {}
        self._lock = Lock()

    def check(self, key: str) -> None:
        now = datetime.now(timezone.utc)
        with self._lock:
            attempts = self._attempts.setdefault(key, deque())
            cutoff = now - self.window
            while attempts and attempts[0] <= cutoff:
                attempts.popleft()
            if len(attempts) >= self.limit:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many attempts. Please try again later.",
                )
            attempts.append(now)

    def clear(self) -> None:
        with self._lock:
            self._attempts.clear()


class RedisRateLimiter:
    def __init__(self, limit: int, window_seconds: int) -> None:
        self.limit = limit
        self.window_seconds = window_seconds
        self._client = (
            Redis.from_url(settings.redis_url)
            if Redis is not None
            else None
        )

    def check(self, key: str) -> None:
        if self._client is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Distributed rate limiting is unavailable",
            )
        redis_key = f"sms:rate-limit:{key}"
        count = self._client.incr(redis_key)
        if count == 1:
            self._client.expire(redis_key, self.window_seconds)
        if count > self.limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many attempts. Please try again later.",
            )

    def clear(self) -> None:
        if self._client is not None:
            for key in self._client.scan_iter("sms:rate-limit:*"):
                self._client.delete(key)


def create_limiter(limit: int, window_seconds: int):
    if settings.rate_limit_backend == "redis":
        return RedisRateLimiter(limit=limit, window_seconds=window_seconds)
    return InMemoryRateLimiter(limit=limit, window_seconds=window_seconds)


login_limiter = create_limiter(limit=10, window_seconds=60)
reset_limiter = create_limiter(limit=5, window_seconds=300)
school_login_limiter = create_limiter(limit=10, window_seconds=60)
school_reset_limiter = create_limiter(limit=5, window_seconds=300)


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    return request.client.host if request.client else "unknown"

