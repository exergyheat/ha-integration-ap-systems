"""DataUpdateCoordinator for APsystems."""
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import APsystemsAPI, APsystemsAPIError, APsystemsAuthError
from .const import (
    DOMAIN,
    SCAN_INTERVAL_SYSTEM,
)

_LOGGER = logging.getLogger(__name__)


class APsystemsCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Class to manage fetching APsystems data."""

    def __init__(
        self,
        hass: HomeAssistant,
        api: APsystemsAPI,
        system_id: str,
    ) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL_SYSTEM,
        )
        self.api = api
        self.system_id = system_id
        self._system_details: dict[str, Any] | None = None
        self._inverters: dict[str, Any] | None = None
        self._meters: dict[str, Any] | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from API."""
        try:
            # Fetch system summary (main polling data)
            summary = await self.api.get_system_summary(self.system_id)
            
            # Fetch system details on first run or periodically
            if self._system_details is None:
                self._system_details = await self.api.get_system_details(self.system_id)
            
            # Fetch inverters on first run
            if self._inverters is None:
                try:
                    self._inverters = await self.api.get_system_inverters(self.system_id)
                except APsystemsAPIError as err:
                    _LOGGER.debug("Could not fetch inverters: %s", err)
                    self._inverters = {"data": []}
            
            # Fetch meters if available (optional, may return 1001 - No data)
            if self._meters is None:
                try:
                    self._meters = await self.api.get_system_meters(self.system_id)
                except APsystemsAPIError as err:
                    _LOGGER.debug("Could not fetch meters: %s", err)
                    self._meters = {"data": []}
            
            # Get inverter data - data is a list of ECUs, each with an 'inverter' list
            inverter_data = self._inverters.get("data", []) if self._inverters else []
            
            # Get meter data - data is a list of meter IDs
            meter_data = self._meters.get("data", []) if self._meters else []
            
            # Combine all data
            data = {
                "summary": summary.get("data", {}),
                "details": self._system_details.get("data", {}) if self._system_details else {},
                "inverters": inverter_data,
                "meters": meter_data,
                "ecus": [],
            }
            
            # Extract ECU information from system details
            # API returns "ecu" as a list of ECU ID strings like ["216000248204"]
            if self._system_details:
                ecu_list = self._system_details.get("data", {}).get("ecu", [])
                if ecu_list:
                    for ecu_id in ecu_list:
                        # ecu_id is a string, not a dict
                        if ecu_id:
                            try:
                                # Fetch ECU summary
                                ecu_summary = await self.api.get_ecu_summary(
                                    self.system_id,
                                    ecu_id,
                                )
                                
                                # Try to get current power from minutely data
                                current_power = await self.api.get_current_power(
                                    self.system_id,
                                    ecu_id,
                                )
                                
                                ecu_info = {
                                    "id": ecu_id,
                                    "summary": ecu_summary.get("data", {}),
                                    "current_power": current_power,
                                }
                                data["ecus"].append(ecu_info)
                                
                            except APsystemsAPIError as err:
                                _LOGGER.debug("Could not fetch ECU %s data: %s", ecu_id, err)
            
            return data
            
        except APsystemsAuthError as err:
            _LOGGER.error("Authentication error: %s", err)
            raise UpdateFailed(f"Authentication error: {err}") from err
        except APsystemsAPIError as err:
            _LOGGER.error("Error communicating with API: %s", err)
            raise UpdateFailed(f"Error communicating with API: {err}") from err

    async def async_refresh_details(self) -> None:
        """Refresh system details and inverter list."""
        try:
            self._system_details = await self.api.get_system_details(self.system_id)
            self._inverters = await self.api.get_system_inverters(self.system_id)
            self._meters = await self.api.get_system_meters(self.system_id)
            await self.async_request_refresh()
        except APsystemsAPIError as err:
            _LOGGER.error("Error refreshing details: %s", err)
