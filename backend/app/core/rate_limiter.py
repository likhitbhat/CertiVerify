import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple
from fastapi import HTTPException, Request, status
from app.config import settings


class InMemoryRateLimiter:
    """Thread-safe sliding-window rate limiter and failed-login lockout store."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._windows: Dict[str, Deque[float]] = defaultdict(deque)
        self._failed_logins: Dict[str, Tuple[int, float]] = {}

    def reset(self) -> None:
        with self._lock:
            self._windows.clear()
            self._failed_logins.clear()

    def check_rate_limit(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._windows[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - q[0])))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please slow down and try again shortly.",
                    headers={"Retry-After": str(retry_after)},
                )
            q.append(now)

    def check_login_lockout(self, email: str) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return
        norm = email.strip().lower()
        now = time.monotonic()
        with self._lock:
            entry = self._failed_logins.get(norm)
            if not entry:
                return
            count, locked_until = entry
            if locked_until > now:
                retry_after = max(1, int(locked_until - now))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Account temporarily locked due to repeated failed login attempts. Try again later.",
                    headers={"Retry-After": str(retry_after)},
                )
            if locked_until > 0 and locked_until <= now:
                del self._failed_logins[norm]

    def record_login_failure(self, email: str) -> None:
        if not settings.RATE_LIMIT_ENABLED:
            return
        norm = email.strip().lower()
        now = time.monotonic()
        with self._lock:
            count, locked_until = self._failed_logins.get(norm, (0, 0.0))
            if locked_until and locked_until <= now:
                count = 0
            count += 1
            if count >= settings.MAX_LOGIN_FAILURES:
                locked_until = now + settings.LOGIN_LOCKOUT_SECONDS
            else:
                locked_until = 0.0
            self._failed_logins[norm] = (count, locked_until)

    def clear_login_failures(self, email: str) -> None:
        norm = email.strip().lower()
        with self._lock:
            self._failed_logins.pop(norm, None)


rate_limiter = InMemoryRateLimiter()


def get_client_identifier(request: Request) -> str:
    if request and request.client and request.client.host:
        return request.client.host
    return "unknown"


def rate_limit_dependency(bucket: str, limit_attr: str):
    def _dep(request: Request) -> None:
        max_req = getattr(settings, limit_attr, 60)
        client_ip = get_client_identifier(request)
        rate_limiter.check_rate_limit(f"{bucket}:{client_ip}", max_requests=max_req, window_seconds=60)

    return _dep
