"""API client for APsystems."""
import asyncio
import base64
import hashlib
import hmac
import logging
import time
import uuid
from typing import Any

import aiohttp

from .const import (
    API_BASE_URL,
    API_ERROR_CODES,
    API_SUCCESS,
    API_TIMEOUT,
    ENERGY_LEVEL_MINUTELY,
    HEADER_APP_ID,
    HEADER_NONCE,
    HEADER_SIGNATURE,
    HEADER_SIGNATURE_METHOD,
    HEADER_TIMESTAMP,
    SIGNATURE_METHOD_HMAC_SHA256,
)

_LOGGER = logging.getLogger(__name__)


class APsystemsAPIError(Exception):
    """Base exception for APsystems API errors."""


class APsystemsAuthError(APsystemsAPIError):
    """Authentication error."""


class APsystemsRateLimitError(APsystemsAPIError):
    """Rate limit exceeded error."""


class APsystemsAPI:
    """API client for APsystems."""

    def __init__(
        self,
        app_id: str,
        app_secret: str,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        """Initialize the API client."""
        self._app_id = app_id
        self._app_secret = app_secret
        self._session = session
        self._close_session = False

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get aiohttp session."""
        if self._session is None:
            self._session = aiohttp.ClientSession()
            self._close_session = True
        return self._session

    async def close(self) -> None:
        """Close the session."""
        if self._session and self._close_session:
            await self._session.close()
            self._session = None

    def _generate_signature(
        self,
        timestamp: str,
        nonce: str,
        full_path: str,
        http_method: str = "GET",
        signature_method: str = SIGNATURE_METHOD_HMAC_SHA256,
    ) -> str:
        """Generate API signature.
        
        Signature format:
        X-CA-Timestamp + "/" + X-CA-Nonce + "/" + X-CA-AppId + "/" + 
        RequestPath + "/" + HTTPMethod + "/" + X-CA-Signature-Method
        
        Note: RequestPath is "The last segment of the path" according to APsystems docs.
        For example: /user/api/v2/systems/details/B20E876615338049 -> B20E876615338049
        """
        # Extract the last segment of the path (after the last /)
        request_path = full_path.split("/")[-1]
        
        # Build the signature string
        signature_string = (
            f"{timestamp}/{nonce}/{self._app_id}/{request_path}/{http_method}/{signature_method}"
        )
        
        _LOGGER.debug("Signature string: %s", signature_string)
        
        # Generate HMAC signature
        if signature_method == SIGNATURE_METHOD_HMAC_SHA256:
            signature_bytes = hmac.new(
                self._app_secret.encode("utf-8"),
                signature_string.encode("utf-8"),
                hashlib.sha256,
            ).digest()
        else:  # HmacSHA1
            signature_bytes = hmac.new(
                self._app_secret.encode("utf-8"),
                signature_string.encode("utf-8"),
                hashlib.sha1,
            ).digest()
        
        # Base64 encode the signature
        return base64.b64encode(signature_bytes).decode("utf-8")

    def _build_headers(
        self,
        request_path: str,
        http_method: str = "GET",
    ) -> dict[str, str]:
        """Build request headers with signature."""
        timestamp = str(int(time.time() * 1000))  # Milliseconds
        nonce = str(uuid.uuid4()).replace("-", "")  # UUID without hyphens
        signature_method = SIGNATURE_METHOD_HMAC_SHA256
        
        signature = self._generate_signature(
            timestamp=timestamp,
            nonce=nonce,
            full_path=request_path,
            http_method=http_method,
            signature_method=signature_method,
        )
        
        return {
            HEADER_APP_ID: self._app_id,
            HEADER_TIMESTAMP: timestamp,
            HEADER_NONCE: nonce,
            HEADER_SIGNATURE_METHOD: signature_method,
            HEADER_SIGNATURE: signature,
            "Content-Type": "application/json",
        }

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Make API request."""
        session = await self._get_session()
        url = f"{API_BASE_URL}{endpoint}"
        
        # Build query string for signature if params exist
        request_path = endpoint
        
        headers = self._build_headers(request_path=request_path, http_method=method)
        
        _LOGGER.debug("Request: %s %s", method, url)
        _LOGGER.debug("Headers: %s", {k: v for k, v in headers.items() if k != HEADER_SIGNATURE})
        
        try:
            async with asyncio.timeout(API_TIMEOUT):
                async with session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    params=params,
                ) as response:
                    response_text = await response.text()
                    _LOGGER.debug("Response status: %s", response.status)
                    _LOGGER.debug("Response body: %s", response_text[:500])
                    
                    if response.status == 401:
                        raise APsystemsAuthError("Authentication failed - check App ID and App Secret")
                    
                    if response.status == 429:
                        raise APsystemsRateLimitError("Rate limit exceeded")
                    
                    response.raise_for_status()
                    
                    data = await response.json()
                    
                    # Check API response code
                    if "code" in data:
                        code = str(data["code"])
                        if code != API_SUCCESS:
                            error_msg = API_ERROR_CODES.get(code, f"Unknown error code: {code}")
                            
                            # Handle different error types
                            if code == "1001":
                                # "No data" - log as debug, still raise but it's expected for some endpoints
                                _LOGGER.debug("API returned no data: %s - %s", code, error_msg)
                                raise APsystemsAPIError(error_msg)
                            elif code in ("2001", "2002", "2003", "2004", "3001", "3002", "3003", "3004"):
                                # Authentication/authorization errors
                                _LOGGER.error("API authentication error: %s - %s", code, error_msg)
                                raise APsystemsAuthError(error_msg)
                            elif code in ("2005", "7001", "7002", "7003"):
                                # Rate limit errors
                                _LOGGER.error("API rate limit error: %s - %s", code, error_msg)
                                raise APsystemsRateLimitError(error_msg)
                            else:
                                # Other errors
                                _LOGGER.error("API error: %s - %s", code, error_msg)
                                raise APsystemsAPIError(error_msg)
                    
                    return data
                    
        except asyncio.TimeoutError as err:
            _LOGGER.error("Timeout communicating with APsystems API")
            raise APsystemsAPIError("Timeout communicating with API") from err
        except aiohttp.ClientError as err:
            _LOGGER.error("Error communicating with APsystems API: %s", err)
            raise APsystemsAPIError(f"Error communicating with API: {err}") from err

    async def get_system_details(self, system_id: str) -> dict[str, Any]:
        """Get system details."""
        endpoint = f"/user/api/v2/systems/details/{system_id}"
        return await self._request("GET", endpoint)

    async def get_system_inverters(self, system_id: str) -> dict[str, Any]:
        """Get all inverters for a system."""
        endpoint = f"/user/api/v2/systems/inverters/{system_id}"
        return await self._request("GET", endpoint)

    async def get_system_meters(self, system_id: str) -> dict[str, Any]:
        """Get all meters for a system."""
        endpoint = f"/user/api/v2/systems/meters/{system_id}"
        return await self._request("GET", endpoint)

    async def get_system_summary(self, system_id: str) -> dict[str, Any]:
        """Get system energy summary."""
        endpoint = f"/user/api/v2/systems/summary/{system_id}"
        return await self._request("GET", endpoint)

    async def get_system_energy(
        self,
        system_id: str,
        energy_level: str,
        date_range: str,
    ) -> dict[str, Any]:
        """Get system energy by period."""
        endpoint = f"/user/api/v2/systems/energy/{system_id}"
        params = {
            "energy_level": energy_level,
            "date_range": date_range,
        }
        return await self._request("GET", endpoint, params=params)

    async def get_ecu_summary(self, system_id: str, ecu_id: str) -> dict[str, Any]:
        """Get ECU energy summary."""
        endpoint = f"/user/api/v2/systems/{system_id}/devices/ecu/summary/{ecu_id}"
        return await self._request("GET", endpoint)

    async def get_ecu_energy(
        self,
        system_id: str,
        ecu_id: str,
        energy_level: str,
        date_range: str,
    ) -> dict[str, Any]:
        """Get ECU energy by period."""
        endpoint = f"/user/api/v2/systems/{system_id}/devices/ecu/energy/{ecu_id}"
        params = {
            "energy_level": energy_level,
            "date_range": date_range,
        }
        return await self._request("GET", endpoint, params=params)

    async def get_meter_summary(self, system_id: str, meter_id: str) -> dict[str, Any]:
        """Get meter energy summary."""
        endpoint = f"/user/api/v2/systems/{system_id}/devices/meter/summary/{meter_id}"
        return await self._request("GET", endpoint)

    async def get_meter_period(
        self,
        system_id: str,
        meter_id: str,
        date_range: str,
    ) -> dict[str, Any]:
        """Get meter period data."""
        endpoint = f"/user/api/v2/systems/{system_id}/devices/meter/period/{meter_id}"
        params = {"date_range": date_range}
        return await self._request("GET", endpoint, params=params)

    async def get_inverter_summary(
        self,
        system_id: str,
        inverter_uid: str,
    ) -> dict[str, Any]:
        """Get inverter energy summary."""
        endpoint = f"/user/api/v2/systems/{system_id}/devices/inverter/summary/{inverter_uid}"
        return await self._request("GET", endpoint)

    async def get_inverter_energy(
        self,
        system_id: str,
        inverter_uid: str,
        energy_level: str,
        date_range: str,
    ) -> dict[str, Any]:
        """Get inverter energy by period."""
        endpoint = f"/user/api/v2/systems/{system_id}/devices/inverter/energy/{inverter_uid}"
        params = {
            "energy_level": energy_level,
            "date_range": date_range,
        }
        return await self._request("GET", endpoint, params=params)

    async def get_storage_latest(self, system_id: str, storage_id: str) -> dict[str, Any]:
        """Get latest storage status."""
        endpoint = f"/installer/api/v2/systems/{system_id}/devices/storage/latest/{storage_id}"
        return await self._request("GET", endpoint)

    async def get_storage_summary(
        self,
        system_id: str,
        storage_id: str,
    ) -> dict[str, Any]:
        """Get storage energy summary."""
        endpoint = f"/installer/api/v2/systems/{system_id}/devices/storage/summary/{storage_id}"
        return await self._request("GET", endpoint)

    async def get_storage_period(
        self,
        system_id: str,
        storage_id: str,
        date_range: str,
    ) -> dict[str, Any]:
        """Get storage period data."""
        endpoint = f"/installer/api/v2/systems/{system_id}/devices/storage/period/{storage_id}"
        params = {"date_range": date_range}
        return await self._request("GET", endpoint, params=params)

    async def get_current_power(self, system_id: str, ecu_id: str) -> float | None:
        """Get current power output from minutely data.
        
        Returns the most recent power reading in Watts from the minutely endpoint.
        This represents the current solar flux/production of the system.
        """
        try:
            from datetime import datetime
            
            date_range = datetime.now().strftime("%Y-%m-%d")
            data = await self.get_ecu_energy(
                system_id=system_id,
                ecu_id=ecu_id,
                energy_level=ENERGY_LEVEL_MINUTELY,
                date_range=date_range,
            )
            
            # Extract latest power value from minutely data
            # Response structure: {"code": 0, "data": {"time": [...], "power": [...], "energy": [...], "today": "..."}}
            if "data" in data and isinstance(data["data"], dict):
                power_list = data["data"].get("power", [])
                if power_list and isinstance(power_list, list) and len(power_list) > 0:
                    # Get the most recent power reading (last item in list)
                    latest_power = power_list[-1]
                    # Convert to float if it's a string
                    try:
                        return float(latest_power) if latest_power else None
                    except (ValueError, TypeError):
                        _LOGGER.debug("Could not convert power value to float: %s", latest_power)
                        return None
            
            return None
            
        except Exception as err:
            _LOGGER.debug("Could not fetch current power: %s", err)
            return None
