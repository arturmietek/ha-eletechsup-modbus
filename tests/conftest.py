"""Fixtures: the real HA Modbus broker over an in-memory connection."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.const import CONF_DEVICE, CONF_TYPE
from homeassistant.core import HomeAssistant

from custom_components.eletechsup.const import (
    CONF_BAUDRATE,
    CONF_MODEL,
    CONF_PARITY,
    CONF_STOPBITS,
    CONF_UNIT_ID,
    DOMAIN,
)

SERIAL_PORT = "/dev/serial/by-id/usb-1a86_USB_Single_Serial-if00"
UNIT_ID = 31

ENTRY_DATA = {
    CONF_TYPE: "serial",
    CONF_DEVICE: SERIAL_PORT,
    CONF_BAUDRATE: 9600,
    CONF_PARITY: "none",
    CONF_STOPBITS: 1,
    CONF_MODEL: "r4ivb02",
    CONF_UNIT_ID: UNIT_ID,
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load custom_components/ in every test."""


class ReopenableConnection(MockModbusConnection):
    """One in-memory link that survives the broker closing it."""

    def __init__(self) -> None:
        super().__init__()
        self.closes = 0

    async def close(self) -> None:
        self.closes += 1
        self.simulate_connection_lost()


@pytest.fixture
def connection() -> Generator[ReopenableConnection]:
    """Every link the broker opens is this one in-memory connection."""
    conn = ReopenableConnection()
    with patch(
        "homeassistant.components.modbus.connection.ModbusConnection",
        side_effect=lambda params: conn,
    ):
        yield conn


@pytest.fixture
def unit(connection: MockModbusConnection) -> MockModbusUnit:
    """An R4IVB02 at UNIT_ID: 12.34 mA and 4.00 mA, 1:1, 9600 8N1."""
    module = connection.for_unit(UNIT_ID)
    module.input[0x0000] = [1234, 400]
    module.holding[0x00C0] = [1000, 1000]
    module.holding[0x00FE] = [3, 0]
    return module


@pytest.fixture
def entry(hass: HomeAssistant) -> MockConfigEntry:
    """An R4IVB02 on the serial port."""
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        title="R4IVB02 31",
        data=ENTRY_DATA,
        unique_id=f"serial:{SERIAL_PORT}:{UNIT_ID}",
    )
    config_entry.add_to_hass(hass)
    return config_entry


@pytest.fixture
async def loaded_entry(
    hass: HomeAssistant, entry: MockConfigEntry, unit: MockModbusUnit
) -> MockConfigEntry:
    """The R4IVB02, set up."""
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
