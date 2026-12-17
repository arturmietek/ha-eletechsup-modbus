"""Constants for the Eletechsup acquisition module integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "eletechsup"

MANUFACTURER: Final = "Eletechsup"

TYPE_TCP: Final = "tcp"
TYPE_SERIAL: Final = "serial"

CONF_BAUDRATE: Final = "baudrate"
CONF_PARITY: Final = "parity"
CONF_STOPBITS: Final = "stopbits"
CONF_UNIT_ID: Final = "unit_id"
CONF_MODEL: Final = "model"
CONF_SCAN_INTERVAL: Final = "scan_interval"

DEFAULT_PORT: Final = 502
DEFAULT_BAUDRATE: Final = 9600
"""Factory baud rate of the modules."""
DEFAULT_PARITY: Final = "none"
PARITIES: Final = {"none": "N", "even": "E", "odd": "O"}
"""Parity option to the letter modbus-connection takes."""
DEFAULT_STOPBITS: Final = 1
DEFAULT_UNIT_ID: Final = 1
"""Factory address of the modules."""
DEFAULT_MODEL: Final = "r4ivb02"
DEFAULT_SCAN_INTERVAL: Final = 10
"""Seconds between reads of the inputs."""

MIN_SCAN_INTERVAL: Final = 1
MAX_SCAN_INTERVAL: Final = 3600

SETTINGS_INTERVAL: Final = timedelta(hours=1)
"""Corrections and link settings only change when someone reprograms them."""
