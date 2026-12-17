"""Polling for Eletechsup acquisition modules."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
import logging

from modbus_connection import ModbusError

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN, SETTINGS_INTERVAL
from .module import AcquisitionModule, Settings

_LOGGER = logging.getLogger(__name__)

type EletechsupConfigEntry = ConfigEntry[EletechsupCoordinator]


@dataclass(frozen=True, slots=True)
class EletechsupData:
    """What the entities read from."""

    inputs: tuple[float, ...]
    settings: Settings | None
    """None until the settings were read once."""


class EletechsupCoordinator(DataUpdateCoordinator[EletechsupData]):
    """Read the inputs every poll; the settings only every hour."""

    config_entry: EletechsupConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: EletechsupConfigEntry,
        module: AcquisitionModule,
        interval: timedelta,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=interval,
        )
        self.module = module
        self._settings_read_at: datetime | None = None

    async def _async_update_data(self) -> EletechsupData:
        try:
            inputs = await self.module.async_read_inputs()
        except ModbusError as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="update_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        return EletechsupData(inputs, await self._async_settings())

    async def _async_settings(self) -> Settings | None:
        """Re-read the settings when they are due, else keep the last ones."""
        previous = self.data.settings if self.data else None
        now = dt_util.utcnow()
        if (
            self._settings_read_at is not None
            and now - self._settings_read_at < SETTINGS_INTERVAL
        ):
            return previous
        try:
            settings = await self.module.async_read_settings()
        except ModbusError as err:
            # Configuration only: never fail the measurement poll over it.
            _LOGGER.debug("%s: could not read the settings: %s", self.name, err)
            return previous
        self._settings_read_at = now
        return settings

    def async_set_correction(self, channel: int, ratio: int) -> None:
        """Record a correction the module acknowledged, ahead of the next read."""
        settings = self.data.settings
        if settings is None:
            return
        corrections = list(settings.corrections)
        corrections[channel - 1] = ratio
        self.async_set_updated_data(
            replace(
                self.data,
                settings=replace(settings, corrections=tuple(corrections)),
            )
        )
