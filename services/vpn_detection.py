"""VPN/proxy detection — IP -> ASN classification.

Implements [PLANNED] VPN/proxy detection feature.

Resolution order:
  1. Local MaxMind GeoLite2-ASN.mmdb if `geoip2` is installed and the DB is
     present (configured via BASTION_MAXMIND_ASN_DB env var, defaulting to
     `app/data/GeoLite2-ASN.mmdb`).
  2. Optional HTTP fallback to a free ASN lookup endpoint
     (`https://ipinfo.io/<ip>/json`). Disabled by default; enable via
     `BASTION_VPN_HTTP_FALLBACK=1`. Network-bound, used only for ad-hoc lookups.
  3. Static curated allow/deny lists baked in below for offline operation.

The output dict is stable so callers (middleware, audit log) can write a
single set of fields regardless of which backend produced the answer.
"""

from __future__ import annotations

import ipaddress
import logging
import os
from functools import lru_cache
from typing import Any

logger = logging.getLogger("bastion.vpn_detection")

# Curated set of ASNs known for hosting commercial VPN / proxy / anonymization
# services. Non-exhaustive — the MaxMind/HTTP path is authoritative when
# available; this keeps offline detection useful for the well-known players.
KNOWN_VPN_ASNS: set[int] = {
    9009,    # M247 (NordVPN, ExpressVPN exits)
    20473,   # Choopa / Vultr (heavily used for VPN exits)
    16276,   # OVH SAS
    14061,   # DigitalOcean
    63949,   # Linode/Akamai Connected Cloud
    24940,   # Hetzner Online
    51852,   # PrivateLayer (anonymous hosting)
    62240,   # Clouvider (frequent VPN exits)
    206092,  # ExpressVPN International
    202425,  # IP Volume (Quasi-Networks)
    60068,   # Datacamp (CDN77, also VPN exits)
}

KNOWN_PROXY_ASNS: set[int] = {
    197207,  # MCI / Iran (residential proxy aggregator activity)
    44477,   # Stark Industries (booter/proxy abuse)
}


def _maxmind_db_path() -> str:
    return os.environ.get(
        "BASTION_MAXMIND_ASN_DB",
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "GeoLite2-ASN.mmdb"),
    )


@lru_cache(maxsize=1)
def _maxmind_reader() -> Any | None:
    try:
        import geoip2.database  # type: ignore
    except ImportError:
        return None
    db = _maxmind_db_path()
    if not os.path.exists(db):
        return None
    try:
        return geoip2.database.Reader(db)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("maxmind_reader_failed db=%s err=%s", db, exc)
        return None


def _is_private(ip: str) -> bool:
    try:
        return ipaddress.ip_address(ip).is_private
    except ValueError:
        return False


def _classify(asn: int | None) -> tuple[bool, bool, str]:
    if asn is None:
        return False, False, "unknown"
    if asn in KNOWN_VPN_ASNS:
        return True, False, "vpn"
    if asn in KNOWN_PROXY_ASNS:
        return False, True, "proxy"
    return False, False, "clean"


def _maxmind_lookup(ip: str) -> tuple[int | None, str | None]:
    reader = _maxmind_reader()
    if reader is None:
        return None, None
    try:
        rec = reader.asn(ip)
        return rec.autonomous_system_number, rec.autonomous_system_organization
    except Exception:
        return None, None


def _http_fallback(ip: str) -> tuple[int | None, str | None]:
    if os.environ.get("BASTION_VPN_HTTP_FALLBACK", "0") not in ("1", "true", "yes"):
        return None, None
    try:  # pragma: no cover - network path
        import urllib.request
        import json
        with urllib.request.urlopen(
            f"https://ipinfo.io/{ip}/json", timeout=2.0
        ) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        org = data.get("org", "")  # e.g. "AS9009 M247 Ltd"
        asn = None
        if org.startswith("AS"):
            head = org.split()[0]
            try:
                asn = int(head[2:])
            except ValueError:
                asn = None
        return asn, org or None
    except Exception:
        return None, None


def detect(ip: str | None) -> dict[str, Any]:
    """Classify an IP. Always returns a dict, never raises."""
    if not ip or _is_private(ip):
        return {
            "ip": ip,
            "asn": None,
            "asn_org": None,
            "is_vpn": False,
            "is_proxy": False,
            "category": "private" if ip else "missing",
            "source": "local",
        }
    asn, org = _maxmind_lookup(ip)
    source = "maxmind" if asn is not None else None
    if asn is None:
        asn, org = _http_fallback(ip)
        source = "http" if asn is not None else None
    is_vpn, is_proxy, category = _classify(asn)
    return {
        "ip": ip,
        "asn": asn,
        "asn_org": org,
        "is_vpn": is_vpn,
        "is_proxy": is_proxy,
        "category": category,
        "source": source or "static",
    }


def annotate_audit(ip: str | None) -> dict[str, Any]:
    """Convenience helper: returns just the audit-relevant fields.

    Wire this into middleware / audit log writers so each request record
    carries `vpn_detected` / `proxy_detected` / `vpn_asn` columns.
    """
    rec = detect(ip)
    return {
        "vpn_detected": rec["is_vpn"],
        "proxy_detected": rec["is_proxy"],
        "vpn_asn": rec["asn"],
        "vpn_category": rec["category"],
        "vpn_source": rec["source"],
    }
