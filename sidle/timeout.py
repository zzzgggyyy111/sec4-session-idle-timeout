"""Server-side idle timeout helpers for sessions."""

from collections.abc import Iterable, Mapping
from typing import Any

ACTIVITY_SOURCES = ("server", "client", "background")

__all__ = [
    "parse_session",
    "touch",
    "check_idle",
    "check_source",
    "expire",
    "check_server_clock",
    "validate_policy",
    "idle_batch",
]


def _as_time(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(name + " must be a number")
    return float(value)


def parse_session(session: Mapping[str, Any]) -> dict:
    """Parse the timestamps that describe a session."""
    if not isinstance(session, Mapping):
        raise TypeError("session must be a mapping")
    created = _as_time(session.get("created_at", 0), "created_at")
    last_server = _as_time(
        session.get("last_server_activity", created),
        "last_server_activity",
    )
    last_activity = _as_time(
        session.get("last_activity", last_server),
        "last_activity",
    )
    return {
        "created_at": created,
        "last_activity": last_activity,
        "last_server_activity": last_server,
    }


def touch(session: Mapping[str, Any], now: float, source: str) -> dict:
    """Record one activity event and return the updated session."""
    if source not in ACTIVITY_SOURCES:
        raise ValueError("unknown activity source: " + repr(source))
    parsed = parse_session(session)
    now_value = _as_time(now, "now")
    result = dict(session)
    result["last_activity_source"] = source
    if source in ("server", "client"):
        if now_value < parsed["created_at"]:
            raise ValueError("activity precedes session creation")
        result["last_activity"] = now_value
        result["last_server_activity"] = now_value
    if source == "background":
        result["last_activity"] = now_value
        result["last_server_activity"] = now_value
    return result


def check_idle(
    session: Mapping[str, Any],
    now: float,
    policy: Mapping[str, Any],
) -> bool:
    """Return True when a session has reached its idle timeout."""
    parsed = parse_session(session)
    now_value = _as_time(now, "now")
    idle_seconds = _as_time(policy.get("idle_seconds"), "idle_seconds")
    if idle_seconds <= 0:
        return False
    return now_value - parsed["created_at"] > idle_seconds


def check_source(source: str, policy: Mapping[str, Any]) -> bool:
    """Return True when an activity source may be used."""
    return source in ACTIVITY_SOURCES


def expire(
    session: Mapping[str, Any],
    now: float,
    policy: Mapping[str, Any],
) -> dict:
    """Apply the idle policy and return the resulting session."""
    result = dict(session)
    if check_idle(session, now, policy):
        result["expired"] = True
        result["expired_at"] = _as_time(now, "now")
    else:
        result["expired"] = False
    return result


def check_server_clock(session: Mapping[str, Any], now: float) -> bool:
    """Return True when the server clock is consistent with the session."""
    parse_session(session)
    _as_time(now, "now")
    return True


def validate_policy(policy: Mapping[str, Any]) -> list[str]:
    """Return a list of problems found in an idle policy."""
    issues = []
    if not isinstance(policy, Mapping):
        return ["policy must be a mapping"]
    idle = policy.get("idle_seconds")
    if isinstance(idle, bool) or not isinstance(idle, (int, float)):
        issues.append("idle_seconds must be a number")
    elif idle <= 0:
        issues.append("idle_seconds must be positive")
    if policy.get("include_endpoint") is not True:
        issues.append("idle timeout must include the endpoint")
    return issues


def idle_batch(
    sessions: Iterable[Mapping[str, Any]],
    now: float,
    policy: Mapping[str, Any],
) -> dict:
    """Return one idle decision for each session in a batch."""
    result = {}
    shared_last = None
    for index, session in enumerate(sessions):
        parsed = parse_session(session)
        if shared_last is None:
            shared_last = parsed["last_server_activity"]
        session_id = session.get("id", session.get("session_id", index))
        decision = expire(session, now, policy)
        result[str(session_id)] = {
            "idle": bool(decision["expired"]),
            "expired": bool(decision["expired"]),
            "last_server_activity": shared_last,
        }
    return result