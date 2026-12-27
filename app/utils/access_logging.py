import logging
import re
import sys
from datetime import datetime, timezone


class UTCFormatter(logging.Formatter):
    def formatTime(self, record, datefmt=None):
        # covers: BAS-034
        return (
            datetime.fromtimestamp(record.created, timezone.utc)
            .isoformat(timespec="milliseconds")
            .replace("+00:00", "Z")
        )


# One-time secrets that may arrive as query parameters (legacy ?token= reset and
# verification links, magic links). Defence in depth: links now carry them in the
# URL fragment, which never reaches the server.
_SECRET_QUERY = re.compile(r"(?i)([?&](?:token|reset_token|code|metrics_token)=)[^&\s\"]*")


def redact_query_secrets(text: str) -> str:
    return _SECRET_QUERY.sub(lambda m: m.group(1) + "[REDACTED]", text)


class RedactQuerySecretsFilter(logging.Filter):
    """Rewrite uvicorn.access records so token-like query values never get logged."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_query_secrets(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(redact_query_secrets(a) if isinstance(a, str) else a
                                for a in record.args)
        return True


def configure_access_logging():
    # covers: BAS-034
    logger = logging.getLogger("uvicorn.access")
    # A handler shared with the root logger must keep root's formatter; the
    # access logger does not propagate, so it gets a handler of its own.
    for shared in [h for h in logger.handlers if h in logging.root.handlers]:
        logger.removeHandler(shared)
    if not logger.handlers:
        logger.addHandler(logging.StreamHandler(sys.stdout))
    formatter = UTCFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    for handler in logger.handlers:
        handler.setFormatter(formatter)
    if not any(isinstance(f, RedactQuerySecretsFilter) for f in logger.filters):
        logger.addFilter(RedactQuerySecretsFilter())
    logger.setLevel(logging.INFO)
    logger.propagate = False
