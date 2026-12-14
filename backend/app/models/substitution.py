from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, JSON, String, UniqueConstraint

from app.core.database import Base


class SubstitutionCache(Base):
    """Candidate picks the LLM made for one ingredient and one dietary profile.

    The key is a hash of (ingredient, role, profile fingerprint) - no email, no
    user id - so a changed profile simply stops matching. Only the *picks* are
    cached, never a safety verdict: every pick is re-validated against the
    caller's current profile each time it is read.
    """

    __tablename__ = "substitution_cache"

    key = Column(String(64), primary_key=True)
    picks = Column(JSON, nullable=False, default=list)   # [{"name": ..., "why": ...}]
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class AgentUsage(Base):
    """How many Substitution Agent runs a user has made on one UTC day."""

    __tablename__ = "agent_usage"
    __table_args__ = (UniqueConstraint("macros_user_id", "day", name="uq_agent_usage_user_day"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    macros_user_id = Column(Integer, nullable=False, index=True)
    day = Column(String(10), nullable=False, index=True)  # YYYY-MM-DD, UTC
    runs = Column(Integer, nullable=False, default=0)
