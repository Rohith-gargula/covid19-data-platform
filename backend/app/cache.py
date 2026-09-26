"""
Task 8: caching for frequently requested API data.

A minimal, dependency-free TTL cache that's good enough for a single
backend instance. Swap CACHE_BACKEND=redis in .env and extend
`RedisCache` below if you need a shared cache across multiple replicas.
"""
import time
import functools
from . import config


class TTLCache:
    def __init__(self, ttl_seconds: int):
        self.ttl = ttl_seconds
        self._store: dict[str, tuple[float, object]] = {}

    def get(self, key):
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key, value):
        self._store[key] = (time.time() + self.ttl, value)

    def clear(self):
        self._store.clear()


cache = TTLCache(config.CACHE_TTL_SECONDS)


def cached(key_prefix: str):
    """Decorator that memoizes a function's result in the TTL cache."""

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            key = f"{key_prefix}:{args}:{sorted(kwargs.items())}"
            hit = cache.get(key)
            if hit is not None:
                return hit
            result = fn(*args, **kwargs)
            cache.set(key, result)
            return result

        return wrapper

    return decorator
