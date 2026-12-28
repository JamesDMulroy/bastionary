import math
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

# Series are keyed by their complete label set. An empty tuple is unlabeled.
counters: dict[str, dict[tuple[tuple[str, str], ...], int]] = {}
gauges: dict[str, dict[tuple[tuple[str, str], ...], float]] = {}


def increment(name: str, labels: dict[str, str] | None = None):
    series = tuple(sorted((labels or {}).items()))
    samples = counters.setdefault(name, {})
    samples[series] = samples.get(series, 0) + 1


def observe(name: str, value: float, labels: dict[str, str] | None = None):
    gauges.setdefault(name, {})[tuple(sorted((labels or {}).items()))] = value


def set_gauge(name: str, value: float, labels: dict[str, str] | None = None):
    gauges.setdefault(name, {})[tuple(sorted((labels or {}).items()))] = value


def format_prometheus() -> str:
    lines = []
    for kind, metrics in (("counter", counters), ("gauge", gauges)):
        for name, samples in metrics.items():
            for labels, value in samples.items():
                pairs = []
                for key, text in labels:
                    escaped = (
                        text.replace(chr(92), chr(92) * 2)
                        .replace(chr(10), chr(92) + "n")
                        .replace(chr(34), chr(92) + chr(34))
                    )
                    pairs.append(f'{key}="{escaped}"')
                label_set = "{" + ",".join(pairs) + "}" if pairs else ""
                if value == float("inf"):
                    value = "+Inf"
                elif value == float("-inf"):
                    value = "-Inf"
                elif isinstance(value, float) and math.isnan(value):
                    value = "NaN"
                lines.append(f"{name}_{kind}{label_set} {value}")
    return "\n".join(lines)

class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        increment("request_count", {"method": request.method, "path": request.url.path})
        observe("request_duration", process_time, {"method": request.method, "path": request.url.path})
        return response
