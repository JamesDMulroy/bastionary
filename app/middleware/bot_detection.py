"""Basic bot detection middleware — flags suspicious requests."""

import re
import time
from collections import defaultdict
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from utils.client_ip import get_client_ip
from fastapi.responses import JSONResponse


# Known bot/scanner user agents
# NOTE: python-requests, curl/, Go-http-client, Java/ are NOT blocked because
# Bastionary is an API-first backend — legitimate clients use these libraries.
# Only block known scrapers, automation tools, and headless browsers.
BOT_PATTERNS = [
    r"scrapy",
    r"libwww-perl",
    r"mechanize",
    r"HeadlessChrome",
    r"PhantomJS",
    r"Selenium",
    r"Puppeteer",
    r"zgrab",
    r"masscan",
    r"nikto",
    r"sqlmap",
]
BOT_RE = re.compile("|".join(BOT_PATTERNS), re.IGNORECASE)

# Exempt paths that bots legitimately hit
EXEMPT_PATHS = {"/health", "/", "/docs", "/openapi.json", "/redoc"}

# Rate tracking: IP -> list of timestamps
_request_times: dict[str, list[float]] = defaultdict(list)
BURST_THRESHOLD = 30  # requests
BURST_WINDOW = 10  # seconds


class BotDetectionMiddleware(BaseHTTPMiddleware):
    """Detect and flag bot-like requests. Doesn't block — sets X-Bot-Score header."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path in EXEMPT_PATHS:
            return await call_next(request)

        ip = get_client_ip(request, default="0.0.0.0")
        ua = request.headers.get("user-agent", "")
        bot_score = 0

        # Check user agent
        if not ua:
            bot_score += 50
        elif BOT_RE.search(ua):
            bot_score += 30

        # Check burst rate
        now = time.monotonic()
        times = _request_times[ip]
        # Clean old entries
        cutoff = now - BURST_WINDOW
        _request_times[ip] = [t for t in times if t > cutoff]
        _request_times[ip].append(now)

        if len(_request_times[ip]) > BURST_THRESHOLD:
            bot_score += 40

        # Missing common headers
        if not request.headers.get("accept"):
            bot_score += 10
        if not request.headers.get("accept-language"):
            bot_score += 10

        # Block if score is very high (obvious bot/scanner)
        if bot_score >= 80:
            return JSONResponse(
                status_code=429,
                content={"ok": False, "error": {"code": "BOT_DETECTED", "message": "Request blocked"}},
            )

        response = await call_next(request)
        response.headers["X-Bot-Score"] = str(bot_score)
        return response
