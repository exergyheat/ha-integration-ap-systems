"""DataUpdateCoordinator for APsystems.

Implements daylight-aware adaptive polling to stay within the APsystems
OpenAPI limit of 1000 calls/month. Only the system summary endpoint is
polled (it returns today/month/year/lifetime energy in a single call);
real-time power is instead approximated downstream with a Derivative helper
on the "Energy Today" sensor.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import APsystemsAPI, APsystemsAPIError, APsystemsAuthError
from .const import (
    DAILY_CALL_BUDGET,
    DOMAIN,
    FALLBACK_INTERVAL,
    SCAN_INTERVAL_CHECK,
    SUN_ENTITY_ID,
)

_LOGGER = logging.getLogger(__name__)


class APsystemsCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch APsystems data with daylight-aware adaptive polling.

    To respect the 1000 calls/month API cap we make at most
    ``DAILY_CALL_BUDGET`` calls per day, spaced evenly across the daylight
    window and skipped entirely while the sun is below the horizon.

    The spacing self-corrects: on every wake the interval is recomputed as
    ``(time until sunset) / (calls remaining today)``. If a poll is missed or
    Home Assistant restarts mid-day, the remaining calls simply re-spread
    across the remaining daylight rather than bunching up or falling behind.
    """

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
            update_interval=SCAN_INTERVAL_CHECK,
        )
        self.api = api
        self.system_id = system_id
        self._system_details: dict[str, Any] | None = None
        # Adaptive-polling state
        self._call_date: Any = None
        self._calls_made_today = 0
        self._last_call_time: datetime | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        """Decide whether to call the API, returning fresh or cached data."""
        now = dt_util.now()

        # Reset the daily budget at local-midnight rollover.
        if self._call_date != now.date():
            self._call_date = now.date()
            self._calls_made_today = 0
            _LOGGER.debug(
                "New day %s — call budget reset to %d", now.date(), DAILY_CALL_BUDGET
            )

        # Always fetch on the first refresh so entities populate immediately.
        if self.data is None:
            return await self._fetch(now, reason="initial refresh")

        # No production at night — skip the call while the sun is down.
        sun = self.hass.states.get(SUN_ENTITY_ID)
        if sun is not None and sun.state == "below_horizon":
            _LOGGER.debug("Sun below horizon — skipping API call")
            return self.data

        # Never exceed the daily budget.
        if self._calls_made_today >= DAILY_CALL_BUDGET:
            _LOGGER.debug(
                "Daily budget of %d reached — skipping until tomorrow",
                DAILY_CALL_BUDGET,
            )
            return self.data

        # Throttle to the adaptive interval.
        interval = self._current_interval(sun, now)
        if self._last_call_time is not None:
            elapsed = now - self._last_call_time
            if elapsed < interval:
                _LOGGER.debug(
                    "Next call in ~%.0f min (interval %.0f min) — skipping",
                    (interval - elapsed).total_seconds() / 60,
                    interval.total_seconds() / 60,
                )
                return self.data

        return await self._fetch(now, reason="scheduled poll")

    def _current_interval(self, sun: Any, now: datetime) -> timedelta:
        """Adaptive spacing = (time until sunset) / (calls remaining today).

        Falls back to a fixed interval when sun data is unavailable.
        """
        remaining_calls = max(1, DAILY_CALL_BUDGET - self._calls_made_today)
        sunset = self._today_sunset(sun)
        if sunset and sunset > now:
            return (sunset - now) / remaining_calls
        return FALLBACK_INTERVAL

    @staticmethod
    def _today_sunset(sun: Any) -> datetime | None:
        """Today's sunset as a tz-aware datetime (valid while the sun is up)."""
        if sun is None:
            return None
        next_setting = sun.attributes.get("next_setting")
        if not next_setting:
            return None
        parsed = dt_util.parse_datetime(next_setting)
        return dt_util.as_local(parsed) if parsed else None

    async def _fetch(self, now: datetime, reason: str) -> dict[str, Any]:
        """Perform the API call(s) and assemble coordinator data."""
        calls = 0
        try:
            summary = await self.api.get_system_summary(self.system_id)
            calls += 1

            # System details (capacity, timezone, status light) are static —
            # fetch once on the first successful poll, then cache.
            if self._system_details is None:
                try:
                    self._system_details = await self.api.get_system_details(
                        self.system_id
                    )
                    calls += 1
                except APsystemsAPIError as err:
                    _LOGGER.debug("Could not fetch system details: %s", err)
                    self._system_details = {"data": {}}
        except APsystemsAuthError as err:
            _LOGGER.error("Authentication error: %s", err)
            raise UpdateFailed(f"Authentication error: {err}") from err
        except APsystemsAPIError as err:
            _LOGGER.error("Error communicating with API: %s", err)
            raise UpdateFailed(f"Error communicating with API: {err}") from err

        self._calls_made_today += calls
        self._last_call_time = now
        _LOGGER.debug(
            "API fetch (%s): %d call(s); %d/%d used today",
            reason,
            calls,
            self._calls_made_today,
            DAILY_CALL_BUDGET,
        )

        return {
            "summary": summary.get("data", {}),
            "details": self._system_details.get("data", {})
            if self._system_details
            else {},
        }

    async def async_refresh_details(self) -> None:
        """Force a re-fetch of static system details on the next poll."""
        self._system_details = None
        await self.async_request_refresh()
