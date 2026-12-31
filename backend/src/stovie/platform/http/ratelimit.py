"""In-memory rate limit for routes that have no table to count in."""

from __future__ import annotations

import time
from collections import defaultdict, deque

from stovie.platform.kernel.errors import RateLimitedError


class RateLimiter:
    """shortcut: in-memory sliding window per process, forgotten on restart; fine for one api process,
    move to a shared store if the api ever runs with several workers."""

    def __init__(self, limit: int, window: float) -> None:
        self.limit, self.window = limit, window
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)

    def hit(self, key: str) -> None:
        now, q = time.monotonic(), self._hits[key]
        while q and q[0] <= now - self.window:
            q.popleft()
        if len(q) >= self.limit:
            raise RateLimitedError("Zu viele Anfragen. Bitte versuche es später erneut.")
        q.append(now)
        if len(self._hits) > 10_000:  # drop idle keys
            for k in [k for k, v in self._hits.items() if not v or v[-1] <= now - self.window]:
                del self._hits[k]
