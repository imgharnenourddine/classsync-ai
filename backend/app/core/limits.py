from collections import deque
from threading import Lock
from time import monotonic

from app.core.errors import APIError


class MinuteThrottle:
    """Bounded per-worker sliding window for a transport peer or authenticated user."""

    def __init__(self, limit: int):
        self.limit = limit
        self.buckets: dict[str, deque[float]] = {}
        self.lock = Lock()

    def check(self, key: str) -> None:
        now = monotonic()
        with self.lock:
            if key not in self.buckets and len(self.buckets) >= 4096:
                self.buckets = {
                    key: times for key, times in self.buckets.items() if now - times[-1] < 60
                }
                if len(self.buckets) >= 4096:
                    raise APIError(
                        429, "rate_limit", "Try again in a minute.", {"Retry-After": "60"}
                    )
            attempts = self.buckets.setdefault(key, deque())
            while attempts and now - attempts[0] >= 60:
                attempts.popleft()
            if len(attempts) >= self.limit:
                raise APIError(429, "rate_limit", "Try again in a minute.", {"Retry-After": "60"})
            attempts.append(now)
