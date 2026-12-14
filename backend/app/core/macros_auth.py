"""Authentication by delegation to Macros-Calculator.

This service issues no tokens and stores no accounts. The client logs in to
Macros-Calculator, then sends that same bearer token here. We validate it by
calling Macros (`GET /api/auth/me`) rather than decoding it ourselves, because
only Macros knows when a token has been revoked by a password change.

Results are cached in memory for a few seconds so a burst of requests (the
extension makes several per analysis) costs one round trip to Macros, while a
revoked token still stops working almost immediately.
"""
import asyncio
import hashlib
import logging
import time
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.services.macros_calculator.client import MacrosUnavailable, macros_calculator_client
from app.services.macros_calculator.profile import UserContext, build_context

logger = logging.getLogger(__name__)

_bearer = HTTPBearer(auto_error=False)

MAX_CACHE_ENTRIES = 1024


@dataclass(frozen=True)
class MacrosUser:
    """The authenticated caller. `id` is the Macros-Calculator user id."""

    id: int
    email: str
    token: str


class _TtlCache:
    """Tiny in-process TTL cache keyed by a hash of the bearer token."""

    def __init__(self, ttl_setting: str = "MACROS_AUTH_CACHE_TTL_S") -> None:
        self._items: Dict[str, Tuple[float, object]] = {}
        self._ttl_setting = ttl_setting

    @staticmethod
    def key(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def get(self, token: str):
        entry = self._items.get(self.key(token))
        if entry is None:
            return None
        expires_at, value = entry
        if expires_at < time.monotonic():
            self._items.pop(self.key(token), None)
            return None
        return value

    def put(self, token: str, value: object) -> None:
        ttl = getattr(settings, self._ttl_setting)
        if ttl <= 0:
            return
        if len(self._items) >= MAX_CACHE_ENTRIES:
            now = time.monotonic()
            for k in [k for k, (exp, _) in self._items.items() if exp < now]:
                self._items.pop(k, None)
            while len(self._items) >= MAX_CACHE_ENTRIES:
                self._items.pop(next(iter(self._items)))
        self._items[self.key(token)] = (time.monotonic() + ttl, value)

    def drop(self, token: str) -> None:
        self._items.pop(self.key(token), None)

    def clear(self) -> None:
        self._items.clear()


_user_cache = _TtlCache()
_context_cache = _TtlCache("MACROS_PROFILE_CACHE_TTL_S")


def invalidate(token: str) -> None:
    """Forget what we know about this token (call after writing to Macros)."""
    _user_cache.drop(token)
    _context_cache.drop(token)


def clear_caches() -> None:
    _user_cache.clear()
    _context_cache.clear()


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired access token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Không kết nối được tới Macros Calculator. Hãy kiểm tra máy chủ Macros đang chạy.",
    )


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> MacrosUser:
    if credentials is None or not credentials.credentials:
        raise _unauthorized()
    token = credentials.credentials

    cached = _user_cache.get(token)
    if cached is not None:
        return cached  # type: ignore[return-value]

    try:
        me = await macros_calculator_client.verify_token(token)
    except MacrosUnavailable as e:
        logger.warning("Macros-Calculator unavailable while verifying a token: %s", e)
        raise _unavailable()
    if not me or me.get("id") is None:
        raise _unauthorized()

    user = MacrosUser(id=int(me["id"]), email=str(me.get("email", "")), token=token)
    _user_cache.put(token, user)
    return user


async def get_user_context(user: MacrosUser = Depends(get_current_user)) -> UserContext:
    """Profile, targets and dietary lists for the caller, read from Macros."""
    cached = _context_cache.get(user.token)
    if cached is not None:
        return cached  # type: ignore[return-value]

    async def _targets() -> dict:
        # Targets add BMR/TDEE and the latest weight, but the analysis still
        # works from the goals in settings if this one call fails.
        try:
            return await macros_calculator_client.get_targets(user.token)
        except MacrosUnavailable as e:
            logger.warning("Could not read targets from Macros-Calculator: %s", e)
            return {}

    try:
        settings_data, targets = await asyncio.gather(
            macros_calculator_client.get_settings(user.token), _targets()
        )
    except MacrosUnavailable as e:
        logger.warning("Macros-Calculator unavailable while reading settings: %s", e)
        raise _unavailable()

    context = build_context(settings_data, targets)
    _context_cache.put(user.token, context)
    return context
