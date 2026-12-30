"""Self-hosters can set the API rate limits; signed-in use is not capped at the old 100/hr."""
from services import access_control

from config import Settings


def test_signed_in_default_allows_normal_use():
    limit, window = access_control.get_rate_limit_for_tier("free")
    assert window == 3600
    assert limit == Settings().rate_limit_user_per_hour == 3600


def test_anonymous_default_unchanged():
    assert access_control.get_rate_limit_for_tier(None) == (Settings().rate_limit_anonymous_per_hour, 3600)
    assert Settings().rate_limit_anonymous_per_hour == 60


def test_limits_read_from_environment(monkeypatch):
    monkeypatch.setenv("BASTION_RATE_LIMIT_USER_PER_HOUR", "9000")
    monkeypatch.setenv("BASTION_RATE_LIMIT_ANONYMOUS_PER_HOUR", "120")
    s = Settings()
    assert s.rate_limit_user_per_hour == 9000
    assert s.rate_limit_anonymous_per_hour == 120
