from datetime import datetime, timedelta, timezone

import pytest

from opnp4nb.config import config, validate_config
from opnp4nb.models.pnp_models import PnpBackoffResponse, PnpEnvelope
from opnp4nb.pnp.backoff import backoff_seconds
from opnp4nb.pnp.render_work_request import split_backoff_seconds

NOW = datetime(2026, 11, 21, 12, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _default_backoff_config(monkeypatch):
    """Independent of the local .env."""
    monkeypatch.setattr(config, "BACKOFF_FAST_HOURS", 3.0)
    monkeypatch.setattr(config, "BACKOFF_SECONDS", 60)


def test_fast_phase_returns_none():
    assert backoff_seconds(NOW, NOW - timedelta(days=9), NOW) is None
    just_before = (
        NOW - timedelta(hours=config.BACKOFF_FAST_HOURS) + timedelta(seconds=1)
    )
    assert backoff_seconds(just_before, just_before, NOW) is None


def test_after_fast_phase_returns_backoff_seconds():
    start = NOW - timedelta(hours=config.BACKOFF_FAST_HOURS)
    assert backoff_seconds(start, start, NOW) == config.BACKOFF_SECONDS
    assert (
        backoff_seconds(None, NOW - timedelta(days=30), NOW) == config.BACKOFF_SECONDS
    )


def test_idle_since_none_falls_back_to_first_seen():
    assert backoff_seconds(None, NOW, NOW) is None


def test_naive_datetimes_from_the_database_are_treated_as_utc():
    old = (NOW - timedelta(days=1)).replace(tzinfo=None)
    recent = (NOW - timedelta(minutes=5)).replace(tzinfo=None)
    assert backoff_seconds(old, old, NOW) == config.BACKOFF_SECONDS
    assert backoff_seconds(recent, old, NOW) is None


def test_validate_config_rejects_bad_backoff(monkeypatch):
    monkeypatch.setattr(config, "BACKOFF_SECONDS", 0)
    monkeypatch.setattr(config, "BACKOFF_FAST_HOURS", -1)
    errors = validate_config(config)
    assert any("BACKOFF_SECONDS" in e for e in errors)
    assert any("BACKOFF_FAST_HOURS" in e for e in errors)


def test_backoff_response_is_parsed():
    data = {
        "pnp": {
            "@xmlns": "urn:cisco:pnp",
            "@version": "1.0",
            "@udi": "PID:C9800-CL-K9,VID:V00,SN:ABC",
            "response": {
                "@correlator": "CiscoPnP-1.0-1",
                "@success": "1",
                "@xmlns": "urn:cisco:pnp:backoff",
            },
        }
    }
    assert isinstance(PnpEnvelope.model_validate(data).root, PnpBackoffResponse)


def test_split_backoff_seconds_never_sends_more_than_59_seconds():
    assert split_backoff_seconds(10) == {"seconds": 10}
    assert split_backoff_seconds(59) == {"seconds": 59}
    assert split_backoff_seconds(60) == {"minutes": 1}
    assert split_backoff_seconds(90) == {"minutes": 1, "seconds": 30}
    assert split_backoff_seconds(3600) == {"hours": 1}
    assert split_backoff_seconds(3661) == {"hours": 1, "minutes": 1, "seconds": 1}
