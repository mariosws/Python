import json
from typing import Any

from loguru import logger
from redis.asyncio import Redis


def _cache_ops():
    from app.metrics import cache_operations
    return cache_operations


class Cache:
    def __init__(self, redis_url: str, default_ttl: int) -> None:
        self._client: Redis | None = None
        self._url = redis_url
        self._default_ttl = default_ttl

    async def connect(self) -> None:
        try:
            self._client = Redis.from_url(self._url, socket_connect_timeout=2, decode_responses=True)
            await self._client.ping()
            logger.info("cache.connected")
        except Exception as exc:
            logger.warning(f"cache.connect_failed ({exc}) — caching disabled")
            self._client = None

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    async def get_json(self, key: str) -> Any | None:
        if self._client is None:
            return None
        try:
            raw = await self._client.get(key)
            if raw is None:
                logger.debug("cache.miss", key=key)
                _cache_ops().labels(operation="get", outcome="miss").inc()
                return None
            logger.debug("cache.hit", key=key)
            _cache_ops().labels(operation="get", outcome="hit").inc()
            return json.loads(raw)
        except Exception as exc:
            logger.warning(f"cache.get_failed key={key} ({exc})")
            _cache_ops().labels(operation="get", outcome="error").inc()
            return None

    async def set_json(self, key: str, value: Any, ttl: int | None = None) -> None:
        if self._client is None:
            return
        try:
            await self._client.set(key, json.dumps(value), ex=ttl or self._default_ttl)
            logger.debug("cache.set", key=key)
            _cache_ops().labels(operation="set", outcome="ok").inc()
        except Exception as exc:
            logger.warning(f"cache.set_failed key={key} ({exc})")
            _cache_ops().labels(operation="set", outcome="error").inc()

    async def delete(self, *keys: str) -> None:
        if self._client is None or not keys:
            return
        try:
            await self._client.delete(*keys)
            logger.debug("cache.delete", keys=keys)
        except Exception as exc:
            logger.warning(f"cache.delete_failed ({exc})")

    async def delete_pattern(self, pattern: str) -> None:
        """SCAN + DEL — never uses KEYS in production."""
        if self._client is None:
            return
        try:
            cursor = 0
            deleted = 0
            while True:
                cursor, keys = await self._client.scan(cursor, match=pattern, count=100)
                if keys:
                    await self._client.delete(*keys)
                    deleted += len(keys)
                if cursor == 0:
                    break
            if deleted:
                logger.debug("cache.delete_pattern", pattern=pattern, deleted=deleted)
        except Exception as exc:
            logger.warning(f"cache.delete_pattern_failed pattern={pattern} ({exc})")
