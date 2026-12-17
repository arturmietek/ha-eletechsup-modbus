"""Tests for the correction ratios."""

from __future__ import annotations

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.number import (
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

ENTITY = "number.r4ivb02_31_channel_2_correction"


async def _set(hass: HomeAssistant, value: float) -> None:
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: ENTITY, ATTR_VALUE: value},
        blocking=True,
    )


async def test_set_writes_the_register(
    hass: HomeAssistant, loaded_entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    writes = []
    unit.on_write(writes.append)
    await _set(hass, 1250)
    assert [(w.address, w.values) for w in writes] == [(0x00C1, [1250])]
    assert hass.states.get(ENTITY).state == "1250"


async def test_out_of_range_is_refused(
    hass: HomeAssistant, loaded_entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    writes = []
    unit.on_write(writes.append)
    with pytest.raises(ServiceValidationError):
        await _set(hass, 3000)
    assert writes == []


async def test_failed_write_raises_and_keeps_value(
    hass: HomeAssistant, loaded_entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    unit.fail_write(0x00C1, ModbusTimeoutError("no answer"))
    with pytest.raises(HomeAssistantError, match="Could not write"):
        await _set(hass, 1100)
    assert hass.states.get(ENTITY).state == "1000"
