"""Update platform for MikroTik SwOS: shows when MikroTik publishes a newer SwOS.

Read-only. Installing stays a manual step in the switch's web UI (Upgrade tab): the entity
does not advertise INSTALL, so Home Assistant shows the new version and its release notes
but offers no install button.
"""

from __future__ import annotations

from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SwosCoordinator, SwosFirmwareCoordinator
from .firmware import is_newer


def _unique_id(entry: ConfigEntry) -> str:
    return f"{entry.entry_id}_firmware_update"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: SwosCoordinator = hass.data[DOMAIN][entry.entry_id]
    firmware = coordinator.firmware

    if firmware is None:
        # Firmware check switched off in the options: drop a previously created entity.
        registry = er.async_get(hass)
        for reg in er.async_entries_for_config_entry(registry, entry.entry_id):
            if reg.domain == "update" and reg.unique_id == _unique_id(entry):
                registry.async_remove(reg.entity_id)
        return

    async_add_entities([SwosFirmwareUpdate(coordinator, firmware, entry)])


class SwosFirmwareUpdate(UpdateEntity):
    """Installed SwOS version against the newest one on MikroTik's upgrade server."""

    _attr_has_entity_name = True
    _attr_translation_key = "firmware"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_supported_features = UpdateEntityFeature.RELEASE_NOTES
    _attr_title = "SwOS"

    def __init__(
        self,
        switch: SwosCoordinator,
        firmware: SwosFirmwareCoordinator,
        entry: ConfigEntry,
    ) -> None:
        self._switch = switch
        self._firmware = firmware
        self._attr_unique_id = _unique_id(entry)
        sys = switch.data.system if switch.data else None
        self._attr_device_info = {
            "identifiers": {(DOMAIN, entry.entry_id)},
            "name": sys.hostname if sys else entry.title,
            "manufacturer": "MikroTik",
        }

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Both sources move the state: the switch (installed version, e.g. after a manual
        # upgrade) and the daily upgrade-server check (latest version).
        self.async_on_remove(self._switch.async_add_listener(self._handle_update))
        self.async_on_remove(self._firmware.async_add_listener(self._handle_update))

    @callback
    def _handle_update(self) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return self._switch.last_update_success and self._switch.data is not None

    @property
    def installed_version(self) -> str | None:
        data = self._switch.data
        return (data.system.firmware or None) if data else None

    @property
    def latest_version(self) -> str | None:
        info = self._firmware.data
        installed = self.installed_version
        if info is None:
            # No answer yet, no internet, or a model the upgrade server does not know.
            return None
        # The upgrade server can lag behind a switch that was upgraded by hand; never
        # report an older version as "latest".
        if installed and not is_newer(info.latest_version, installed):
            return installed
        return info.latest_version

    async def async_release_notes(self) -> str | None:
        info = self._firmware.data
        if info is None or not info.changelog:
            return None
        return f"```\n{info.changelog}\n```"
