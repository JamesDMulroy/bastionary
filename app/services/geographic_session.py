from __future__ import annotations

from dataclasses import dataclass, field
from math import atan2, cos, radians, sin, sqrt
from typing import Any
from urllib.parse import quote

import httpx


@dataclass(slots=True)
class GeoLocation:
    ip: str
    city: str | None = None
    region: str | None = None
    country: str | None = None
    latitude: float | None = None
    longitude: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ip": self.ip,
            "city": self.city,
            "region": self.region,
            "country": self.country,
            "latitude": self.latitude,
            "longitude": self.longitude,
        }


@dataclass(slots=True)
class GeoValidationResult:
    valid: bool
    suspicious: bool
    reason: str
    distance_km: float | None = None
    location: GeoLocation | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "suspicious": self.suspicious,
            "reason": self.reason,
            "distance_km": self.distance_km,
            "location": self.location.to_dict() if self.location else None,
        }


@dataclass
class GeographicSession:
    trusted_locations: set[str] = field(default_factory=set)

    async def validate_session_location(self, session_ip: str, expected_location: str | None) -> GeoValidationResult:
        geo_data = await self.get_geo_from_ip(session_ip)
        if geo_data is None:
            return GeoValidationResult(False, True, "Could not geolocate session IP")

        if expected_location and geo_data.city and geo_data.city.lower() == expected_location.lower():
            return GeoValidationResult(True, False, "City matched expected location", location=geo_data)

        suspicious = self.check_if_location_suspicious(geo_data)
        return GeoValidationResult(not suspicious, suspicious, "Trusted location mismatch" if expected_location else "Location evaluated", location=geo_data)

    async def get_geo_from_ip(self, ip: str) -> GeoLocation | None:
        # Sending a sign-in IP to a third party is the operator's choice: no
        # lookup happens unless BASTION_GEOIP_LOOKUP_URL is set.
        from config import get_settings

        template = (get_settings().geoip_lookup_url or "").strip()
        if not template or "{ip}" not in template:
            return None
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(template.replace("{ip}", quote(ip, safe="")))
                response.raise_for_status()
                data = response.json()
        except Exception:
            return None

        return GeoLocation(
            ip=ip,
            city=data.get("city"),
            region=data.get("region"),
            country=data.get("country_name") or data.get("country"),
            latitude=_to_float(data.get("latitude")),
            longitude=_to_float(data.get("longitude")),
        )

    def check_if_location_suspicious(self, location: GeoLocation) -> bool:
        normalized = " | ".join(filter(None, [location.city, location.region, location.country])).lower()
        if not normalized:
            return True
        if not self.trusted_locations:
            return False
        return normalized not in {v.lower() for v in self.trusted_locations}

    def add_trusted_location(self, location: str) -> None:
        self.trusted_locations.add(location)

    def impossible_travel(self, previous: GeoLocation, current: GeoLocation, minutes_between: float, max_kmh: float = 950.0) -> GeoValidationResult:
        if previous.latitude is None or previous.longitude is None or current.latitude is None or current.longitude is None:
            return GeoValidationResult(True, False, "Insufficient coordinates", location=current)
        distance = haversine_km(previous.latitude, previous.longitude, current.latitude, current.longitude)
        hours = max(minutes_between / 60.0, 1e-6)
        suspicious = distance / hours > max_kmh
        return GeoValidationResult(not suspicious, suspicious, "Impossible travel detected" if suspicious else "Travel speed plausible", distance_km=round(distance, 2), location=current)


def _to_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))
    return r * c
