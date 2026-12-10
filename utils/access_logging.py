import logging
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


def configure_access_logging():
    # covers: BAS-034
    logger = logging.getLogger("uvicorn.access")
    if not logger.handlers:
        logger.addHandler(logging.StreamHandler(sys.stdout))
    formatter = UTCFormatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    for handler in logger.handlers:
        handler.setFormatter(formatter)
    logger.setLevel(logging.INFO)
    logger.propagate = False
