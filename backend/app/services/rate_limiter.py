"""Small in-process sliding-window limiter for the data-management endpoints.

Export, import and bulk delete move or destroy a person's whole history, so each
has a per-user hourly allowance. It lives in memory: one process, one window. A
restart clears it, and a second worker would count separately; that is acceptable
for an allowance that exists to stop runaway scripts, not to meter a paid quota
(the Agent's daily limit, which does matter, is stored in the database).
"""
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple

HOUR = 3600.0

# action -> allowed calls per hour per user
LIMITS: Dict[str, int] = {
    "export": 10,
    "import": 5,
    "bulk_delete": 30,
    "delete_all": 3,
    "meal_plan_generate": 60,
}

_calls: Dict[Tuple[str, int], Deque[float]] = defaultdict(deque)


class TooManyRequests(Exception):
    def __init__(self, retry_after: int):
        super().__init__(retry_after)
        self.retry_after = retry_after


def check(user_id: int, action: str, now: Optional[float] = None) -> None:
    """Count one call, or raise TooManyRequests with the seconds until one frees up."""
    limit = LIMITS[action]
    now = time.monotonic() if now is None else now
    window = _calls[(action, user_id)]
    while window and now - window[0] >= HOUR:
        window.popleft()
    if len(window) >= limit:
        raise TooManyRequests(int(HOUR - (now - window[0])) + 1)
    window.append(now)


def reset() -> None:
    """For tests."""
    _calls.clear()
