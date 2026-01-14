"""The APsystems Solar Monitoring integration."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import APsystemsAPI
from .const import (
    CONF_APP_ID,
    CONF_APP_SECRET,
    CONF_SYSTEM_ID,
    DOMAIN,
)
from .coordinator import APsystemsCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up APsystems from a config entry."""
    session = async_get_clientsession(hass)
    
    api = APsystemsAPI(
        app_id=entry.data[CONF_APP_ID],
        app_secret=entry.data[CONF_APP_SECRET],
        session=session,
    )
    
    coordinator = APsystemsCoordinator(
        hass=hass,
        api=api,
        system_id=entry.data[CONF_SYSTEM_ID],
    )
    
    # Fetch initial data
    await coordinator.async_config_entry_first_refresh()
    
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator
    
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        coordinator: APsystemsCoordinator = hass.data[DOMAIN].pop(entry.entry_id)
        await coordinator.api.close()
    
    return unload_ok
