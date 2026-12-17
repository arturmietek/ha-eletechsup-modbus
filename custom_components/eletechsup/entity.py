"""Base entity for Eletechsup acquisition modules."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER
from .coordinator import EletechsupCoordinator


class EletechsupEntity(CoordinatorEntity[EletechsupCoordinator]):
    """An entity of one acquisition module."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: EletechsupCoordinator, key: str) -> None:
        """Bind the entity to the module's device."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        assert entry.unique_id is not None
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            manufacturer=MANUFACTURER,
            model=coordinator.module.model.name,
            name=entry.title,
        )


class EletechsupChannelEntity(EletechsupEntity):
    """An entity tied to one channel (1-based)."""

    def __init__(
        self,
        coordinator: EletechsupCoordinator,
        kind: str,
        channel: int,
        translation_key: str,
    ) -> None:
        """Name the entity after its channel."""
        super().__init__(coordinator, f"{kind}_{channel}")
        self.channel = channel
        self._attr_translation_key = translation_key
        self._attr_translation_placeholders = {"channel": str(channel)}
