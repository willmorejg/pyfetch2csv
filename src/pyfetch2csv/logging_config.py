"""Centralized loguru configuration.

The GUI logs to a rotating file under the user's config directory and,
optionally, to stderr when running from a terminal for debugging.
"""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from pyfetch2csv.paths import log_dir

_CONFIGURED = False


def configure_logging(*, verbose: bool = False) -> Path:
    """Configure loguru sinks. Safe to call multiple times (idempotent).

    Returns the path to the log file in use.
    """
    global _CONFIGURED

    log_path = log_dir() / "pyfetch2csv.log"

    if _CONFIGURED:
        return log_path

    logger.remove()  # drop the default stderr sink so we control formatting/level

    logger.add(
        log_path,
        rotation="1 MB",
        retention=5,
        level="DEBUG",
        enqueue=True,
        backtrace=False,
        diagnose=False,
    )

    logger.add(
        sys.stderr,
        level="DEBUG" if verbose else "WARNING",
        enqueue=True,
    )

    _CONFIGURED = True
    logger.info("Logging initialized. Log file: {}", log_path)
    return log_path
