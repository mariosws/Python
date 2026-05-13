import sys

from loguru import logger


def configure_logging(level: str, env: str) -> None:
    logger.remove()
    if env == "production":
        logger.add(sys.stdout, level=level, serialize=True)
    else:
        logger.add(
            sys.stdout,
            level=level,
            format="<green>{time:HH:mm:ss}</green> | <level>{level:<8}</level> | {message} | {extra}",
            colorize=True,
        )
