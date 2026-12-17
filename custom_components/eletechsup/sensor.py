"""Measurement and diagnostic sensors of Eletechsup acquisition modules."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_UNIT_ID
from .coordinator import EletechsupConfigEntry, EletechsupCoordinator
from .entity import EletechsupChannelEntity, EletechsupEntity
from .module import BAUD_RATES, PARITIES, Quantity

PARALLEL_UPDATES = 0

DEVICE_CLASSES = {
    Quantity.CURRENT: SensorDeviceClass.CURRENT,
    Quantity.VOLTAGE: SensorDeviceClass.VOLTAGE,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EletechsupConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add one sensor per channel and the diagnostic sensors."""
    coordinator = entry.runtime_data
    model = coordinator.module.model
    async_add_entities(
        [
            *(
                EletechsupInput(coordinator, channel)
                for channel in range(1, model.channels + 1)
            ),
            EletechsupBaudRate(coordinator),
            EletechsupParity(coordinator),
            EletechsupUnitId(coordinator),
        ]
    )


class EletechsupInput(EletechsupChannelEntity, SensorEntity):
    """The reading of one analog input."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_suggested_display_precision = 2

    def __init__(self, coordinator: EletechsupCoordinator, channel: int) -> None:
        """Take unit and device class from the model."""
        model = coordinator.module.model
        super().__init__(coordinator, "input", channel, model.quantity.value)
        self._attr_device_class = DEVICE_CLASSES[model.quantity]
        self._attr_native_unit_of_measurement = model.unit

    @property
    def native_value(self) -> float:
        """The channel's last reading."""
        return self.coordinator.data.inputs[self.channel - 1]


class EletechsupBaudRate(EletechsupEntity, SensorEntity):
    """The RS-485 baud rate programmed into the module."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_options = [str(rate) for rate in BAUD_RATES.values()]
    _attr_translation_key = "baud_rate"

    def __init__(self, coordinator: EletechsupCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "baud_rate")

    @property
    def native_value(self) -> str | None:
        """The baud rate, or None when it was never read or is unknown."""
        settings = self.coordinator.data.settings
        if settings is None or settings.baud_rate is None:
            return None
        return str(settings.baud_rate)


class EletechsupParity(EletechsupEntity, SensorEntity):
    """The RS-485 parity programmed into the module."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_options = list(PARITIES.values())
    _attr_translation_key = "parity"

    def __init__(self, coordinator: EletechsupCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "parity")

    @property
    def native_value(self) -> str | None:
        """The parity, or None when it was never read or is unknown."""
        settings = self.coordinator.data.settings
        return None if settings is None else settings.parity


class EletechsupUnitId(EletechsupEntity, SensorEntity):
    """The Modbus address the module is polled at.

    Read only: readdressing is done with the vendor's tools, then the new
    address is entered under Configure.
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_translation_key = "unit_id"

    def __init__(self, coordinator: EletechsupCoordinator) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, "unit_id")
        self._attr_native_value = coordinator.config_entry.data[CONF_UNIT_ID]
