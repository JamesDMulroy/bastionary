from starlette.middleware.base import BaseHTTPMiddleware
import time
from starlette.requests import Request
from typing import Dict, Optional

# Module-level dicts for counters/gauges
counters: Dict[str, Dict[str, int]] = {}
gauges: Dict[str, Dict[str, float]] = {}

def increment(name: str, labels: Optional[Dict[str, str]] = None):
    labels = labels or {}
    if name not in counters:
        counters[name] = {}
    for label, value in labels.items():
        if label not in counters[name]:
            counters[name][label] = 0
        counters[name][label] += 1

def observe(name: str, value: float, labels: Optional[Dict[str, str]] = None):
    labels = labels or {}
    if name not in gauges:
        gauges[name] = {}
    for label, value in labels.items():
        if label not in gauges[name]:
            gauges[name][label] = 0
        gauges[name][label] = value

def set_gauge(name: str, value: float, labels: Optional[Dict[str, str]] = None):
    labels = labels or {}
    if name not in gauges:
        gauges[name] = {}
    for label, value in labels.items():
        gauges[name][label] = value

def format_prometheus() -> str:
    lines = []
    for name, labels in counters.items():
        for label, value in labels.items():
            lines.append(f"{name}_counter{{label=\"{label}\"}} {value}")
    for name, labels in gauges.items():
        for label, value in labels.items():
            lines.append(f"{name}_gauge{{label=\"{label}\"}} {value}")
    return "\n".join(lines)

class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        increment("request_count", {"method": request.method, "path": request.url.path})
        observe("request_duration", process_time, {"method": request.method, "path": request.url.path})
        return response
