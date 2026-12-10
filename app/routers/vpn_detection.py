"""VPN/proxy detection router — REST surface for the detection service.

Implements [PLANNED] VPN/proxy detection feature.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request

from middleware.auth import require_user, require_superadmin
from models.user import User
from services import vpn_detection
from utils.client_ip import get_client_ip
from utils.errors import success_response

router = APIRouter(prefix="/vpn-detection", tags=["vpn_detection", "security"])


@router.get("/status")
async def get_vpn_detection_status(_admin: User = Depends(require_superadmin)) -> dict:
    return success_response(
        "VPN_DETECTION.STATUS",
        {
            "enabled": True,
            "version": "0.1",
            "known_vpn_asn_count": len(vpn_detection.KNOWN_VPN_ASNS),
            "known_proxy_asn_count": len(vpn_detection.KNOWN_PROXY_ASNS),
            "maxmind_loaded": vpn_detection._maxmind_reader() is not None,
        },
    )


@router.get("/lookup")
async def lookup(
    ip: str = Query(..., description="IPv4 or IPv6 address to classify"),
    _user: User = Depends(require_user),
):
    return success_response("VPN_DETECTION.LOOKUP", vpn_detection.detect(ip))


@router.get("/me")
async def lookup_me(
    request: Request,
    _user: User = Depends(require_user),
):
    """Classify the caller's own IP address."""
    ip = get_client_ip(request, default=None)
    return success_response("VPN_DETECTION.ME", vpn_detection.detect(ip))
