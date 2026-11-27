import pytest

from sidle.timeout import check_idle, expire, idle_batch, parse_session, touch


def _policy(**overrides):
    policy = {
        "idle_seconds": 100,
        "allow_client_activity": False,
        "include_endpoint": True,
    }
    policy.update(overrides)
    return policy


def test_parse_session_reads_timestamps():
    parsed = parse_session(
        {
            "created_at": 1000,
            "last_activity": 1200,
            "last_server_activity": 1150,
        }
    )
    assert parsed["created_at"] == 1000
    assert parsed["last_activity"] == 1200
    assert parsed["last_server_activity"] == 1150
    with pytest.raises(ValueError):
        parse_session({"created_at": 1000, "last_activity": 900})


def test_touch_records_server_activity_only():
    session = {
        "created_at": 100,
        "last_activity": 100,
        "last_server_activity": 100,
    }
    touched = touch(session, 500, "server")
    assert touched["last_server_activity"] == 500
    assert touched["last_activity"] == 500
    ignored = touch(session, 700, "background")
    assert ignored["last_server_activity"] == 100


def test_check_idle_uses_last_activity():
    active = {"created_at": 0, "last_activity": 950, "last_server_activity": 950}
    idle = {"created_at": 0, "last_activity": 100, "last_server_activity": 100}
    assert check_idle(active, 1000, _policy()) is False
    assert check_idle(idle, 1000, _policy()) is True


def test_expire_invalidates_session():
    session = {
        "id": "s1",
        "created_at": 0,
        "last_activity": 100,
        "last_server_activity": 100,
        "active": True,
    }
    expired = expire(session, 1000, _policy())
    assert expired["expired"] is True
    assert expired["active"] is False


def test_idle_batch_keeps_sessions_independent():
    sessions = [
        {
            "id": "active",
            "created_at": 0,
            "last_activity": 950,
            "last_server_activity": 950,
        },
        {
            "id": "idle",
            "created_at": 0,
            "last_activity": 100,
            "last_server_activity": 100,
        },
    ]
    result = idle_batch(sessions, 1000, _policy())
    assert result["active"]["idle"] is False
    assert result["idle"]["idle"] is True