from types import SimpleNamespace

from starlette.datastructures import Headers

from utils.client_ip import get_client_ip


def _request(peer: str | None, headers: dict[str, str] | None = None):
    return SimpleNamespace(
        client=SimpleNamespace(host=peer) if peer else None,
        headers=Headers(headers or {}),
    )


def test_direct_peer_untrusted_ignores_x_forwarded_for():
    request = _request("203.0.113.10", {"X-Forwarded-For": "198.51.100.1"})

    assert get_client_ip(request) == "203.0.113.10"


def test_trusted_peer_x_forwarded_for_resolves_rightmost_untrusted():
    request = _request(
        "127.0.0.1",
        {"X-Forwarded-For": "198.51.100.7, 203.0.113.9, 127.0.0.1"},
    )

    assert get_client_ip(request) == "203.0.113.9"


def test_trusted_peer_cf_connecting_ip_wins():
    request = _request(
        "127.0.0.1",
        {
            "CF-Connecting-IP": "198.51.100.44",
            "X-Forwarded-For": "198.51.100.7, 203.0.113.9",
        },
    )

    assert get_client_ip(request) == "198.51.100.44"


def test_no_forwarded_headers_returns_peer_ip():
    request = _request("127.0.0.1")

    assert get_client_ip(request) == "127.0.0.1"

def test_xff_hops_with_ports_and_brackets_are_normalized():
    request = _request("127.0.0.1", {"X-Forwarded-For": "198.51.100.7, 203.0.113.9:5678, 127.0.0.1"})
    assert get_client_ip(request) == "203.0.113.9"
    request2 = _request("127.0.0.1", {"X-Forwarded-For": "[2001:db8::1]:8080, 127.0.0.1"})
    assert get_client_ip(request2) == "2001:db8::1"


def test_invalid_cf_connecting_ip_falls_through_to_xff():
    request = _request("127.0.0.1", {"CF-Connecting-IP": "not-an-ip", "X-Forwarded-For": "198.51.100.7, 203.0.113.9"})
    assert get_client_ip(request) == "203.0.113.9"
