from collections import deque
from threading import Lock
from time import monotonic

from app.core.errors import APIError


class AuthThrottle:
    """Bounded per-worker limit for login attempts from the transport peer."""

    def __init__(self):
        self.buckets: dict[str, deque[float]] = {}
        self.lock = Lock()

    def check(self, peer: str) -> None:
        now = monotonic()
        with self.lock:
            if peer not in self.buckets and len(self.buckets) >= 4096:
                self.buckets = {
                    key: times for key, times in self.buckets.items() if now - times[-1] < 60
                }
                if len(self.buckets) >= 4096:
                    raise APIError(
                        429, "rate_limit", "Try again in a minute.", {"Retry-After": "60"}
                    )
            attempts = self.buckets.setdefault(peer, deque())
            while attempts and now - attempts[0] >= 60:
                attempts.popleft()
            if len(attempts) >= 30:
                raise APIError(429, "rate_limit", "Try again in a minute.", {"Retry-After": "60"})
            attempts.append(now)
