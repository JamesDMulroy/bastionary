"""Bot/automated account detection service.

Scores registrations and logins on a 0-100 scale and returns a recommendation.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field

# ── Config ─────────────────────────────────────────────────────────────────────

BOT_DETECTION_THRESHOLD_BLOCK: int = 70    # score >= this -> block
BOT_DETECTION_THRESHOLD_CHALLENGE: int = 40  # score >= this -> challenge


# ── Known bad data ─────────────────────────────────────────────────────────────

# Disposable email domains (sample list; extend as needed)
_DISPOSABLE_DOMAINS: frozenset[str] = frozenset({
    "mailinator.com", "guerrillamail.com", "throwam.com", "yopmail.com",
    "trashmail.com", "maildrop.cc", "dispostable.com", "sharklasers.com",
    "guerrillamailblock.com", "spam4.me", "tempmail.com", "temp-mail.org",
    "fakeinbox.com", "filzmail.com", "throwam.com", "spamgourmet.com",
    "10minutemail.com", "discard.email", "mailnull.com", "mailnesia.com",
})

# Common bot user-agent patterns
_BOT_UA_RE = re.compile(
    r"(scrapy|libwww-perl|mechanize|headlesschrome|phantomjs|selenium|"
    r"puppeteer|zgrab|masscan|nikto|sqlmap|python-requests|go-http-client|"
    r"java/|curl/|wget/|nmap|dirbuster)",
    re.IGNORECASE,
)

# Known bad IP ranges (RFC-5737 examples + tor exit list placeholders)
_BAD_CIDRS: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
for _cidr in [
    "192.0.2.0/24",   # TEST-NET-1 (RFC 5737) — example; replace with real blocklists
    "198.51.100.0/24",  # TEST-NET-2
    "203.0.113.0/24",   # TEST-NET-3
]:
    try:
        _BAD_CIDRS.append(ipaddress.ip_network(_cidr, strict=False))
    except ValueError:
        pass


def _is_bad_ip(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
        return any(addr in net for net in _BAD_CIDRS)
    except ValueError:
        return False


def _is_disposable_email(email: str) -> bool:
    domain = email.split("@")[-1].lower() if "@" in email else ""
    return domain in _DISPOSABLE_DOMAINS


def _is_bot_user_agent(user_agent: str) -> bool:
    if not user_agent:
        return True  # missing UA is suspicious for a browser-facing registration
    return bool(_BOT_UA_RE.search(user_agent))


def _recommendation(score: int) -> str:
    if score >= BOT_DETECTION_THRESHOLD_BLOCK:
        return "block"
    if score >= BOT_DETECTION_THRESHOLD_CHALLENGE:
        return "challenge"
    return "allow"


# ── Public API ─────────────────────────────────────────────────────────────────

@dataclass
class BotScore:
    score: int
    signals: list[str] = field(default_factory=list)
    recommendation: str = "allow"


def score_registration(
    ip: str,
    email: str,
    user_agent: str,
    timing_ms: float,
) -> BotScore:
    """Score a registration attempt. Returns BotScore with recommendation."""
    score = 0
    signals: list[str] = []

    if _is_disposable_email(email):
        score += 40
        signals.append("disposable_email")

    if _is_bad_ip(ip):
        score += 35
        signals.append("bad_ip_range")

    if timing_ms < 500:
        score += 25
        signals.append("suspiciously_fast_form_fill")

    if _is_bot_user_agent(user_agent):
        score += 20
        signals.append("bot_user_agent")

    score = min(score, 100)
    return BotScore(score=score, signals=signals, recommendation=_recommendation(score))


def score_login(
    ip: str,
    user_agent: str,
    attempts_last_hour: int,
) -> BotScore:
    """Score a login attempt based on behavioral signals."""
    score = 0
    signals: list[str] = []

    if attempts_last_hour > 20:
        score += 50
        signals.append("rapid_login_attempts")
    elif attempts_last_hour > 10:
        score += 25
        signals.append("elevated_login_attempts")

    if _is_bad_ip(ip):
        score += 35
        signals.append("bad_ip_range")

    if _is_bot_user_agent(user_agent):
        score += 20
        signals.append("bot_user_agent")

    score = min(score, 100)
    return BotScore(score=score, signals=signals, recommendation=_recommendation(score))
