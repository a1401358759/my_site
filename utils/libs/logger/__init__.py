import inspect
import logging
import sys
from pathlib import Path

from loguru import logger

_configured = False


class InterceptHandler(logging.Handler):
    def emit(self, record):
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno
        frame, depth = inspect.currentframe(), 0
        while frame and (depth == 0 or frame.f_code.co_filename == logging.__file__):
            frame = frame.f_back
            depth += 1
        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def setup_logging(log_dir):
    global _configured
    if _configured:
        return logger
    log_dir = Path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    logger.add(
        log_dir / "app.log",
        level="DEBUG",
        rotation="00:00",
        retention="10 days",
        encoding="utf-8",
    )
    logger.add(
        log_dir / "error.log",
        level="ERROR",
        rotation="00:00",
        retention="10 days",
        encoding="utf-8",
    )
    logging.basicConfig(handlers=[InterceptHandler()], level=logging.INFO, force=True)
    _configured = True
    return logger
