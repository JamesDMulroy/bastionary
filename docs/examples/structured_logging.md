import structlog

# Create a logger with a custom format and a rotating file handler
logging.basicConfig(
    format="%(asctime)s %(name)s - %(levelname)s: %(message)s",
    datefmt="iso",
    handlers=[
        structlog.Printer(),
        structlog.FileHandler(
            rotate=True,
            maxLogSize=1000000,
            backupCount=5
        )
    ],
    level="DEBUG"
)

logger = structlog.get_logger("my_app")

logger.debug("This is a debug message")
logger.info("This is an info message")
logger.warn("This is a warn message")
logger.error("This is an error message")
