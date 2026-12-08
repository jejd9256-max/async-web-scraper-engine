"""Per-host asynchronous rate limiter."""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict


class HostRateLimiter:
    """Enforces a minimum interval between requests to the same hostname."""

    def __init__(self, requests_per_second: float = 2.0) -> None:
        if requests_per_second <= 0:
            raise ValueError("requests_per_second must be positive")
        self.min_interval = 1.0 / requests_per_second
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._last_request: dict[str, float] = {}

    async def wait(self, host: str) -> None:
        lock = self._locks[host.lower()]
        async with lock:
            now = time.monotonic()
            prev = self._last_request.get(host.lower())
            if prev is not None:
                elapsed = now - prev
                if elapsed < self.min_interval:
                    await asyncio.sleep(self.min_interval - elapsed)
            self._last_request[host.lower()] = time.monotonic()
