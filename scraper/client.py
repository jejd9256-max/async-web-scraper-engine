"""Asynchronous HTTP client with concurrency limit and exponential backoff retries."""

from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass
from typing import Iterable
from urllib.parse import urlparse

import httpx

from scraper.rate_limiter import HostRateLimiter

DEFAULT_USER_AGENTS = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
)
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


@dataclass(slots=True)
class FetchResult:
    url: str
    status_code: int
    text: str
    error: str = ""

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 400 and not self.error


class AsyncScraperClient:
    """Async httpx wrapper with per-host rate limiting, semaphore pooling, and retries."""

    def __init__(
        self,
        max_concurrency: int = 5,
        requests_per_second: float = 2.0,
        max_retries: int = 3,
        base_backoff: float = 0.4,
        timeout: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._semaphore = asyncio.Semaphore(max(1, max_concurrency))
        self._limiter = HostRateLimiter(requests_per_second=requests_per_second)
        self.max_retries = max(0, max_retries)
        self.base_backoff = base_backoff
        self._client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            transport=transport,
        )

    async def __aenter__(self) -> AsyncScraperClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def fetch(self, url: str) -> FetchResult:
        host = urlparse(url).netloc or "default"
        async with self._semaphore:
            last_error = ""
            for attempt in range(self.max_retries + 1):
                await self._limiter.wait(host)
                headers = {"User-Agent": random.choice(DEFAULT_USER_AGENTS)}
                try:
                    resp = await self._client.get(url, headers=headers)
                    if resp.status_code not in RETRYABLE_STATUS:
                        return FetchResult(url=str(resp.url), status_code=resp.status_code, text=resp.text)
                    last_error = f"HTTP {resp.status_code}"
                    retry_after = resp.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after and retry_after.isdigit() else self._backoff_delay(attempt)
                except httpx.HTTPError as exc:
                    last_error = str(exc)
                    delay = self._backoff_delay(attempt)

                if attempt < self.max_retries:
                    await asyncio.sleep(delay)

            return FetchResult(url=url, status_code=0, text="", error=last_error)

    async def fetch_many(self, urls: Iterable[str]) -> list[FetchResult]:
        return await asyncio.gather(*(self.fetch(u) for u in urls))

    def _backoff_delay(self, attempt: int) -> float:
        return self.base_backoff * (2**attempt) + random.uniform(0.0, 0.15)
