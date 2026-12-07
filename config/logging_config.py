import sys

from loguru import logger
from config.settings import BASE_DIR


LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(
    parents=True,
    exist_ok=True
)


LOG_FORMAT = (
    "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
    "{level: <8} | "
    "{extra[module]} | "
    "{function}:{line} | "
    "{message}"
)


# Remove default logger
logger.remove()


# Default module
logger.configure(
    extra={"module": "application"}
)


# Terminal logging
logger.add(
    sys.stderr,
    level="INFO",
    format=LOG_FORMAT,
    colorize=True
)


# Complete application logs
logger.add(
    LOG_DIR / "application.log",
    level="DEBUG",
    format=LOG_FORMAT,
    rotation="10 MB",
    retention="30 days",
    compression="zip",
    enqueue=True,
    diagnose=False
)


# Separate module logs
MODULES = [
    "data_generation",
    "database",
    "etl",
    "eda",
    "features",
    "forecasting",
    "evaluation",
    "optimization",
    "api",
    "dashboard"
]


for module in MODULES:

    logger.add(
        LOG_DIR / f"{module}.log",
        level="DEBUG",
        format=LOG_FORMAT,
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        enqueue=True,
        diagnose=False,
        filter=lambda record, m=module: (
            record["extra"].get("module") == m
        )
    )


# Centralized error logs
logger.add(
    LOG_DIR / "errors.log",
    level="ERROR",
    format=LOG_FORMAT,
    rotation="5 MB",
    retention="60 days",
    compression="zip",
    enqueue=True,
    diagnose=False
)


def get_logger(module):

    return logger.bind(module=module)