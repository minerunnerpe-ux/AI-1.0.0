"""Timestamped file logging that stays silent on the console in service mode."""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

SERVICE_MODE_ENV = "ASSISTANT_SERVICE_MODE"
_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_ROOT_LOGGER = "assistant"


def setup_logging(data_dir: Path, *, service_mode: bool | None = None) -> logging.Logger:
    """Configure the assistant logger to write data/assistant.log.

    In service mode (pythonw / no console) nothing is written to stdout, so the
    console handler is omitted entirely and the file is the only sink.
    """
    if service_mode is None:
        service_mode = os.environ.get(SERVICE_MODE_ENV, "") == "1"
    data_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger(_ROOT_LOGGER)
    root.setLevel(logging.INFO)
    if root.handlers:
        return root
    file_handler = RotatingFileHandler(
        data_dir / "assistant.log",
        maxBytes=2_000_000,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setFormatter(logging.Formatter(_LOG_FORMAT))
    root.addHandler(file_handler)
    if not service_mode:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        root.addHandler(console_handler)
    root.propagate = False
    return root


def get_logger(name: str) -> logging.Logger:
    """Return a child logger such as assistant.config for one module."""
    return logging.getLogger(f"{_ROOT_LOGGER}.{name}")
