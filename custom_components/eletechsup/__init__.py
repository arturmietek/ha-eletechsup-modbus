"""Eletechsup Modbus RTU analog acquisition modules."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.modbus import async_get_unit
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import (
    CONF_MODEL,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .coordinator import EletechsupConfigEntry, EletechsupCoordinator
from .helpers import modbus_params
from .module import MODELS, AcquisitionModule

PLATFORMS: list[Platform] = [Platform.NUMBER, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup_entry(hass: HomeAssistant, entry: EletechsupConfigEntry) -> bool:
    """Set up an acquisition module from a config entry."""
    unit = async_get_unit(
        hass, entry, modbus_params(entry.data), entry.data[CONF_UNIT_ID]
    )
    interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    coordinator = EletechsupCoordinator(
        hass,
        entry,
        AcquisitionModule(unit, MODELS[entry.data[CONF_MODEL]]),
        timedelta(seconds=interval),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EletechsupConfigEntry) -> bool:
    """Unload a config entry; the shared connection is released by the broker."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
