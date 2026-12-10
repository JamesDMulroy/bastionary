from __future__ import annotations

import ipaddress
from functools import lru_cache
from typing import TypeAlias

from starlette.requests import Request

from config import get_settings

IPNetwork: TypeAlias = ipaddress.IPv4Network | ipaddress.IPv6Network


def _peer_host(request: Request) -> str | None:
    return request.client.host if request.client else None


@lru_cache(maxsize=64)
def _trusted_networks(proxies: tuple[str, ...]) -> tuple[IPNetwork, ...]:
    networks = []
    for proxy in proxies:
        try:
            networks.append(ipaddress.ip_network(proxy, strict=False))
        except ValueError:
            continue
    return tuple(networks)


def _is_trusted(ip: str | None) -> bool:
    if not ip:
        return False
    try:
        parsed = ipaddress.ip_address(ip)
    except ValueError:
        return False
    proxies = tuple(get_settings().trusted_proxies)
    return any(parsed in network for network in _trusted_networks(proxies))


def _normalize_hop(hop: str) -> str:
    h = hop.strip()
    if h.startswith("[") and "]" in h:
        inner = h[1 : h.index("]")]
        try:
            ipaddress.ip_address(inner)
            return inner
        except ValueError:
            return h
    if h.count(":") == 1:
        head = h.rsplit(":", 1)[0]
        try:
            ipaddress.ip_address(head)
            return head
        except ValueError:
            return h
    return h


def _xff_hops(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [_normalize_hop(hop) for hop in raw.split(",") if hop.strip()]


def get_client_ip(request: Request, default: str | None = "unknown") -> str | None:
    peer = _peer_host(request)
    if not peer:
        return default
    if not _is_trusted(peer):
        return peer
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip:
        candidate = _normalize_hop(cf_ip)
        try:
            ipaddress.ip_address(candidate)
            return candidate
        except ValueError:
            pass
    hops = _xff_hops(request.headers.get("X-Forwarded-For"))
    for hop in reversed(hops):
        if not _is_trusted(hop):
            return hop
    return peer
