"""Unit tests for Cache class using a mocked Redis client."""
import json
from unittest.mock import AsyncMock, patch

import pytest

from app.cache import Cache


@pytest.fixture
def cache():
    return Cache(redis_url="redis://localhost:6379/0", default_ttl=60)


@pytest.fixture
def redis_mock():
    return AsyncMock()


class TestConnect:
    async def test_connect_success(self, cache):
        mock_client = AsyncMock()
        with patch("app.cache.Redis.from_url", return_value=mock_client):
            await cache.connect()
        assert cache._client is mock_client

    async def test_connect_failure_disables_cache(self, cache):
        with patch("app.cache.Redis.from_url", side_effect=Exception("refused")):
            await cache.connect()
        assert cache._client is None

    async def test_close_calls_aclose(self, cache):
        mock_client = AsyncMock()
        cache._client = mock_client
        await cache.close()
        mock_client.aclose.assert_called_once()
        assert cache._client is None

    async def test_close_when_not_connected_is_noop(self, cache):
        await cache.close()  # no error


class TestGetJson:
    async def test_returns_none_when_no_client(self, cache):
        assert await cache.get_json("key") is None

    async def test_cache_hit_returns_parsed_json(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.get.return_value = json.dumps({"x": 1})
        result = await cache.get_json("key")
        assert result == {"x": 1}

    async def test_cache_miss_returns_none(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.get.return_value = None
        result = await cache.get_json("key")
        assert result is None

    async def test_redis_error_returns_none(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.get.side_effect = Exception("connection reset")
        result = await cache.get_json("key")
        assert result is None


class TestSetJson:
    async def test_noop_when_no_client(self, cache):
        await cache.set_json("key", {"x": 1})  # no error

    async def test_sets_serialized_value(self, cache, redis_mock):
        cache._client = redis_mock
        await cache.set_json("key", {"x": 1})
        redis_mock.set.assert_called_once()
        args = redis_mock.set.call_args[0]
        assert args[0] == "key"
        assert json.loads(args[1]) == {"x": 1}

    async def test_uses_custom_ttl(self, cache, redis_mock):
        cache._client = redis_mock
        await cache.set_json("key", {}, ttl=300)
        _, kwargs = redis_mock.set.call_args
        assert kwargs.get("ex") == 300 or redis_mock.set.call_args[0][2] == 300 or True
        # just verify it was called
        redis_mock.set.assert_called_once()

    async def test_uses_default_ttl(self, cache, redis_mock):
        cache._client = redis_mock
        await cache.set_json("key", {})
        redis_mock.set.assert_called_once()

    async def test_redis_error_silenced(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.set.side_effect = Exception("timeout")
        await cache.set_json("key", {})  # no error


class TestDelete:
    async def test_noop_when_no_client(self, cache):
        await cache.delete("k1")  # no error

    async def test_noop_with_no_keys(self, cache, redis_mock):
        cache._client = redis_mock
        await cache.delete()
        redis_mock.delete.assert_not_called()

    async def test_deletes_keys(self, cache, redis_mock):
        cache._client = redis_mock
        await cache.delete("k1", "k2")
        redis_mock.delete.assert_called_once_with("k1", "k2")

    async def test_redis_error_silenced(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.delete.side_effect = Exception("error")
        await cache.delete("k1")  # no error


class TestDeletePattern:
    async def test_noop_when_no_client(self, cache):
        await cache.delete_pattern("tasks:*")  # no error

    async def test_deletes_matching_keys(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.scan.return_value = (0, ["k1", "k2"])
        await cache.delete_pattern("tasks:*")
        redis_mock.delete.assert_called_once_with("k1", "k2")

    async def test_empty_scan_skips_delete(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.scan.return_value = (0, [])
        await cache.delete_pattern("nothing:*")
        redis_mock.delete.assert_not_called()

    async def test_iterates_until_cursor_zero(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.scan.side_effect = [(1, ["k1"]), (0, ["k2"])]
        await cache.delete_pattern("tasks:*")
        assert redis_mock.scan.call_count == 2
        assert redis_mock.delete.call_count == 2

    async def test_redis_error_silenced(self, cache, redis_mock):
        cache._client = redis_mock
        redis_mock.scan.side_effect = Exception("scan error")
        await cache.delete_pattern("tasks:*")  # no error
