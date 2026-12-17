"""Per-channel correction ratios of Eletechsup acquisition modules."""

from __future__ import annotations

from modbus_connection import ModbusError

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import EletechsupConfigEntry, EletechsupCoordinator
from .entity import EletechsupChannelEntity
from .module import CORRECTION_MAX, CORRECTION_MIN

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EletechsupConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one correction ratio per channel."""
    coordinator = entry.runtime_data
    async_add_entities(
        EletechsupCorrection(coordinator, channel)
        for channel in range(1, coordinator.module.model.channels + 1)
    )


class EletechsupCorrection(EletechsupChannelEntity, NumberEntity):
    """The ratio the module scales one channel by; 1000 is 1:1."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX
    _attr_native_min_value = CORRECTION_MIN
    _attr_native_max_value = CORRECTION_MAX
    _attr_native_step = 1

    def __init__(self, coordinator: EletechsupCoordinator, channel: int) -> None:
        """Initialize the number."""
        super().__init__(coordinator, "correction", channel, "correction")

    @property
    def native_value(self) -> int | None:
        """The ratio, or None until the settings were read."""
        settings = self.coordinator.data.settings
        return None if settings is None else settings.corrections[self.channel - 1]

    async def async_set_native_value(self, value: float) -> None:
        """Write the ratio to the module."""
        ratio = int(value)
        try:
            await self.coordinator.module.async_set_correction(self.channel, ratio)
        except ModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        self.coordinator.async_set_correction(self.channel, ratio)
