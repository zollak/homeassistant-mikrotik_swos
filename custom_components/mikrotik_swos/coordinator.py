"""DataUpdateCoordinator for MikroTik SwOS."""

from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.httpx_client import get_async_client
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN, FIRMWARE_CHECK_HOURS
from .firmware import FirmwareInfo, fetch_firmware_info
from .swos_api import SwosApi, SwosApiError, SwosAuthError, SwitchData

_LOGGER = logging.getLogger(__name__)


class SwosCoordinator(DataUpdateCoordinator[SwitchData]):
    """Fetch data from a MikroTik SwOS switch."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, api: SwosApi, scan_interval: int = DEFAULT_SCAN_INTERVAL) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.api = api
        self.firmware: SwosFirmwareCoordinator | None = None

    async def _async_update_data(self) -> SwitchData:
        try:
            return await self.api.fetch_data()
        except SwosAuthError as err:
            raise ConfigEntryAuthFailed("Authentication failed") from err
        except SwosApiError as err:
            raise UpdateFailed(f"Error communicating with switch: {err}") from err
        except Exception as err:
            raise UpdateFailed(f"Unexpected error: {err}") from err


class SwosFirmwareCoordinator(DataUpdateCoordinator[FirmwareInfo | None]):
    """Once a day, ask MikroTik's upgrade server for the newest SwOS of this model.

    Kept apart from the switch coordinator: it talks to the internet, not to the switch,
    and a failure here must never mark the switch entities unavailable.
    """

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, switch: SwosCoordinator) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_firmware",
            update_interval=timedelta(hours=FIRMWARE_CHECK_HOURS),
        )
        self._switch = switch

    async def _async_update_data(self) -> FirmwareInfo | None:
        data = self._switch.data
        model = data.system.model if data else ""
        if not model:
            return None
        try:
            return await fetch_firmware_info(get_async_client(self.hass), model)
        except Exception as err:  # the check is best effort; never break the integration
            raise UpdateFailed(f"Firmware check failed: {err}") from err
