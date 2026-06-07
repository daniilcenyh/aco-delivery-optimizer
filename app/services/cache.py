"""Result caching with Redis or in-memory fallback."""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)

_memory_cache: dict[str, tuple[float, Any]] = {}


class CacheService:
    """Cache wrapper supporting Redis and in-memory storage."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._redis = None
        self._redis_available = False
        self._init_redis()

    def _init_redis(self) -> None:
        if not self.settings.use_redis:
            return
        try:
            import redis

            self._redis = redis.from_url(
                self.settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=1,
            )
            self._redis.ping()
            self._redis_available = True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Redis unavailable, using in-memory cache: %s", exc)
            self._redis = None
            self._redis_available = False

    @property
    def is_redis_available(self) -> bool:
        return self._redis_available

    @staticmethod
    def make_key(prefix: str, payload: dict[str, Any]) -> str:
        """Create deterministic cache key from request payload."""
        serialized = json.dumps(payload, sort_keys=True, default=str)
        digest = hashlib.sha256(serialized.encode()).hexdigest()
        return f"{prefix}:{digest}"

    def get(self, key: str) -> Any | None:
        """Retrieve cached value."""
        if self._redis_available and self._redis is not None:
            try:
                raw = self._redis.get(key)
                if raw is not None:
                    return json.loads(raw)
            except Exception as exc:  # noqa: BLE001
                logger.warning("Redis get failed: %s", exc)

        entry = _memory_cache.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        import time

        if time.time() > expires_at:
            del _memory_cache[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        """Store value in cache."""
        ttl = ttl or self.settings.cache_ttl_seconds
        serialized = json.dumps(value, default=str)

        if self._redis_available and self._redis is not None:
            try:
                self._redis.setex(key, ttl, serialized)
                return
            except Exception as exc:  # noqa: BLE001
                logger.warning("Redis set failed: %s", exc)

        import time

        _memory_cache[key] = (time.time() + ttl, value)

    def clear(self) -> None:
        """Clear in-memory cache (for tests)."""
        _memory_cache.clear()
