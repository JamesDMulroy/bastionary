"""Sign-in IPs are never sent to a lookup service unless the operator sets one."""

import asyncio

import httpx
from services.geographic_session import GeographicSession

from config import get_settings


def test_no_lookup_without_url(monkeypatch):
    monkeypatch.setattr(get_settings(), "geoip_lookup_url", "")

    def fail(*a, **k):
        raise AssertionError("no outbound request expected")

    monkeypatch.setattr(httpx.AsyncClient, "get", fail)
    assert asyncio.run(GeographicSession().get_geo_from_ip("203.0.113.9")) is None


def test_lookup_uses_configured_url(monkeypatch):
    monkeypatch.setattr(get_settings(), "geoip_lookup_url", "https://geo.example/{ip}/json")
    seen = {}

    async def fake_get(self, url, *a, **k):
        seen["url"] = url
        return httpx.Response(200, json={"city": "Calgary", "latitude": "51.0", "longitude": "-114.0"},
                              request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    loc = asyncio.run(GeographicSession().get_geo_from_ip("203.0.113.9"))
    assert seen["url"] == "https://geo.example/203.0.113.9/json"
    assert loc is not None and loc.city == "Calgary" and loc.latitude == 51.0
