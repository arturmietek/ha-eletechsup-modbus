"""Tests for setup, polling, unload and sharing the serial port."""

from __future__ import annotations

from datetime import timedelta

from freezegun.api import FrozenDateTimeFactory
from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from homeassistant.components.modbus.connection import DATA_MODBUS_CONNECTIONS
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .conftest import ENTRY_DATA, SERIAL_PORT, UNIT_ID, ReopenableConnection
from custom_components.eletechsup.const import CONF_MODEL, CONF_UNIT_ID, DOMAIN


async def test_entities_and_states(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    entities = er.async_entries_for_config_entry(entity_registry, loaded_entry.entry_id)
    assert sorted(e.entity_id for e in entities) == [
        "number.r4ivb02_31_channel_1_correction",
        "number.r4ivb02_31_channel_2_correction",
        "sensor.r4ivb02_31_baud_rate",
        "sensor.r4ivb02_31_channel_1_current",
        "sensor.r4ivb02_31_channel_2_current",
        "sensor.r4ivb02_31_modbus_address",
        "sensor.r4ivb02_31_parity",
    ]
    current = hass.states.get("sensor.r4ivb02_31_channel_1_current")
    assert current.state == "12.34"
    assert current.attributes["unit_of_measurement"] == "mA"
    assert current.attributes["device_class"] == "current"
    assert current.attributes["state_class"] == "measurement"
    assert hass.states.get("sensor.r4ivb02_31_channel_2_current").state == "4.0"
    assert hass.states.get("number.r4ivb02_31_channel_1_correction").state == "1000"
    assert hass.states.get("sensor.r4ivb02_31_baud_rate").state == "9600"
    assert hass.states.get("sensor.r4ivb02_31_parity").state == "none"
    assert hass.states.get("sensor.r4ivb02_31_modbus_address").state == "31"


async def test_device(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, loaded_entry.unique_id), loaded_entry.entry_id
    )
    assert device.manufacturer == "Eletechsup"
    assert device.model == "R4IVB02"
    assert device.name == "R4IVB02 31"


async def test_voltage_model(
    hass: HomeAssistant, entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    hass.config_entries.async_update_entry(
        entry, title="R4CVA02 31", data={**ENTRY_DATA, CONF_MODEL: "r4cva02"}
    )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    voltage = hass.states.get("sensor.r4cva02_31_channel_1_voltage")
    assert voltage.state == "12.34"
    assert voltage.attributes["unit_of_measurement"] == "V"
    assert voltage.attributes["device_class"] == "voltage"


async def test_poll_reads_only_inputs_until_settings_are_due(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    unit.input[0x0000] = [2000, 500]
    unit.read_events.clear()

    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.r4ivb02_31_channel_1_current").state == "20.0"
    assert [(e.register_type, e.address, e.count) for e in unit.read_events] == [
        ("input", 0, 2)
    ]


async def test_settings_reread_hourly(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    unit.holding[0x00FE] = [4, 1]
    unit.holding[0x00C0] = [1010, 990]
    freezer.tick(timedelta(hours=1, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert hass.states.get("sensor.r4ivb02_31_baud_rate").state == "19200"
    assert hass.states.get("sensor.r4ivb02_31_parity").state == "even"
    assert hass.states.get("number.r4ivb02_31_channel_2_correction").state == "990"


async def test_settings_failure_does_not_break_readings(
    hass: HomeAssistant, entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    unit.fail_read(0x00C0, ModbusTimeoutError("no answer"))
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.r4ivb02_31_channel_1_current").state == "12.34"
    assert hass.states.get("sensor.r4ivb02_31_baud_rate").state == "unknown"
    assert hass.states.get("number.r4ivb02_31_channel_1_correction").state == "unknown"


async def test_setup_retries_when_module_silent(
    hass: HomeAssistant, entry: MockConfigEntry, unit: MockModbusUnit
) -> None:
    unit.fail_requests(ModbusTimeoutError("no answer"))
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_entities_unavailable_while_module_silent(
    hass: HomeAssistant,
    loaded_entry: MockConfigEntry,
    unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    unit.fail_requests(ModbusTimeoutError("no answer"))
    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    state = hass.states.get("sensor.r4ivb02_31_channel_1_current")
    assert state.state == STATE_UNAVAILABLE

    unit.fail_requests(None)
    freezer.tick(timedelta(seconds=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.r4ivb02_31_channel_1_current").state == "12.34"


async def test_unload_releases_the_connection(
    hass: HomeAssistant, loaded_entry: MockConfigEntry, connection: ReopenableConnection
) -> None:
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert loaded_entry.state is ConfigEntryState.NOT_LOADED
    assert not hass.data[DATA_MODBUS_CONNECTIONS]
    assert connection.closes == 1


async def test_two_modules_share_one_serial_connection(
    hass: HomeAssistant, loaded_entry: MockConfigEntry, connection: ReopenableConnection
) -> None:
    """The point of the broker: independent entries, one port."""
    other_unit = connection.for_unit(32)
    other_unit.input[0] = [100, 200]
    other = MockConfigEntry(
        domain=DOMAIN,
        title="R4IVB02 32",
        data={**ENTRY_DATA, CONF_UNIT_ID: 32},
        unique_id=f"serial:{SERIAL_PORT}:32",
    )
    other.add_to_hass(hass)
    assert await hass.config_entries.async_setup(other.entry_id)
    await hass.async_block_till_done()

    (shared,) = hass.data[DATA_MODBUS_CONNECTIONS].values()
    assert shared.units == {loaded_entry.entry_id: {UNIT_ID}, other.entry_id: {32}}
    assert hass.states.get("sensor.r4ivb02_32_channel_2_current").state == "2.0"

    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    assert connection.closes == 0
    assert await hass.config_entries.async_unload(other.entry_id)
    assert connection.closes == 1
