"""Run pytest with the supplied HA 2026.12.4 and test plugin 0.13.375."""

import sys
from pathlib import Path

import homeassistant.components.logger as logger  # HA must alias httpx before pytest.
import habluetooth.util
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# The plugin still imports or patches these removed helpers.
if not hasattr(logger, "_clear_logger_overwrites"):
    logger._clear_logger_overwrites = lambda: None
if not hasattr(habluetooth.util, "recover_adapter"):
    habluetooth.util.recover_adapter = None

raise SystemExit(pytest.main(["-q", "--asyncio-mode=auto", *sys.argv[1:]]))
