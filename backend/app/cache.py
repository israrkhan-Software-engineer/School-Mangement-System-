from __future__ import annotations

import json
from typing import Any

from app.config import settings

try:
    from redis import Redis
except ImportError:
    Redis = None


_cache_client = Redis.from_url(settings.redis_url) if Redis is not None else None


def get_cached(key: str) -> Any | None:
    if _cache_client is None:
        return None
    try:
        raw = _cache_client.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


def set_cached(key: str, value: Any, ttl_seconds: int = 30) -> None:
    if _cache_client is None:
        return
    try:
        _cache_client.setex(key, ttl_seconds, json.dumps(value, default=str))
    except Exception:
        return


def delete_cached(key: str) -> None:
    if _cache_client is None:
        return
    try:
        _cache_client.delete(key)
    except Exception:
        return
