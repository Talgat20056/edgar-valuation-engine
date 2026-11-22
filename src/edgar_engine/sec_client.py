"""Rate-limited, caching HTTP client for the SEC EDGAR JSON endpoints."""
from __future__ import annotations

import json
import logging
import time
from pathlib import Path
from typing import Callable

import requests

from .config import MAX_REQUESTS_PER_SECOND, RAW_DIR

log = logging.getLogger(__name__)

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
COMPANY_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"

RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 4


class RateLimiter:
    """Enforces a minimum interval between consecutive requests."""

    def __init__(
        self,
        max_per_second: float = MAX_REQUESTS_PER_SECOND,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not 0 < max_per_second <= 10:
            raise ValueError("SEC allows at most 10 requests per second")
        self.min_interval = 1.0 / max_per_second
        self._clock = clock
        self._sleep = sleep
        self._last: float | None = None

    def wait(self) -> None:
        now = self._clock()
        if self._last is not None:
            delay = self._last + self.min_interval - now
            if delay > 0:
                self._sleep(delay)
                now += delay
        self._last = now


class SECClient:
    def __init__(
        self,
        user_agent: str,
        raw_dir: Path = RAW_DIR,
        session: requests.Session | None = None,
        limiter: RateLimiter | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._headers = {"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}
        self.raw_dir = Path(raw_dir)
        self._session = session or requests.Session()
        self._limiter = limiter or RateLimiter()
        self._sleep = sleep

    def __repr__(self) -> str:  # never expose the contact string
        return f"SECClient(raw_dir={str(self.raw_dir)!r})"

    def get_json(self, url: str, cache_path: Path, refresh: bool = False) -> dict:
        if cache_path.exists() and not refresh:
            log.debug("cache hit %s", cache_path.name)
            with cache_path.open() as fh:
                return json.load(fh)

        for attempt in range(MAX_ATTEMPTS):
            self._limiter.wait()
            resp = self._session.get(url, headers=self._headers, timeout=30)
            if resp.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS - 1:
                backoff = 2.0**attempt
                log.warning("HTTP %s for %s, retrying in %.0fs", resp.status_code, url, backoff)
                self._sleep(backoff)
                continue
            resp.raise_for_status()
            payload = resp.json()
            break

        cache_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache_path.with_suffix(cache_path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload))
        tmp.replace(cache_path)
        log.info("fetched %s", url)
        return payload

    def company_tickers(self, refresh: bool = False) -> dict:
        return self.get_json(TICKERS_URL, self.raw_dir / "company_tickers.json", refresh)

    def company_facts(self, cik: int, refresh: bool = False) -> dict:
        url = COMPANY_FACTS_URL.format(cik=cik)
        path = self.raw_dir / "companyfacts" / f"CIK{cik:010d}.json"
        return self.get_json(url, path, refresh)
