"""Constants for the APsystems integration."""
from datetime import timedelta
from typing import Final

DOMAIN: Final = "apsystems"

# Configuration
CONF_APP_ID: Final = "app_id"
CONF_APP_SECRET: Final = "app_secret"
CONF_SYSTEM_ID: Final = "system_id"

# API Configuration
API_BASE_URL: Final = "https://api.apsystemsema.com:9282"
API_TIMEOUT: Final = 30

# Headers
HEADER_APP_ID: Final = "X-CA-AppId"
HEADER_TIMESTAMP: Final = "X-CA-Timestamp"
HEADER_NONCE: Final = "X-CA-Nonce"
HEADER_SIGNATURE_METHOD: Final = "X-CA-Signature-Method"
HEADER_SIGNATURE: Final = "X-CA-Signature"

# Signature Methods
SIGNATURE_METHOD_HMAC_SHA256: Final = "HmacSHA256"
SIGNATURE_METHOD_HMAC_SHA1: Final = "HmacSHA1"

# API Endpoints
ENDPOINT_SYSTEM_DETAILS: Final = "/user/api/v2/systems/details/{sid}"
ENDPOINT_SYSTEM_INVERTERS: Final = "/user/api/v2/systems/inverters/{sid}"
ENDPOINT_SYSTEM_METERS: Final = "/user/api/v2/systems/meters/{sid}"
ENDPOINT_SYSTEM_SUMMARY: Final = "/user/api/v2/systems/summary/{sid}"
ENDPOINT_SYSTEM_ENERGY: Final = "/user/api/v2/systems/energy/{sid}"
ENDPOINT_ECU_SUMMARY: Final = "/user/api/v2/systems/{sid}/devices/ecu/summary/{eid}"
ENDPOINT_ECU_ENERGY: Final = "/user/api/v2/systems/{sid}/devices/ecu/energy/{eid}"
ENDPOINT_METER_SUMMARY: Final = "/user/api/v2/systems/{sid}/devices/meter/summary/{eid}"
ENDPOINT_METER_PERIOD: Final = "/user/api/v2/systems/{sid}/devices/meter/period/{eid}"
ENDPOINT_INVERTER_SUMMARY: Final = "/user/api/v2/systems/{sid}/devices/inverter/summary/{uid}"
ENDPOINT_INVERTER_ENERGY: Final = "/user/api/v2/systems/{sid}/devices/inverter/energy/{uid}"
ENDPOINT_STORAGE_LATEST: Final = "/installer/api/v2/systems/{sid}/devices/storage/latest/{eid}"
ENDPOINT_STORAGE_SUMMARY: Final = "/installer/api/v2/systems/{sid}/devices/storage/summary/{eid}"
ENDPOINT_STORAGE_PERIOD: Final = "/installer/api/v2/systems/{sid}/devices/storage/period/{eid}"

# Update Intervals
SCAN_INTERVAL_SYSTEM: Final = timedelta(minutes=5)
SCAN_INTERVAL_DETAILS: Final = timedelta(minutes=30)
SCAN_INTERVAL_REALTIME: Final = timedelta(minutes=1)

# Daylight-aware adaptive polling
# The APsystems OpenAPI is capped at 1000 calls/month. We make at most
# DAILY_CALL_BUDGET calls per day (32 × 31 days = 992 ≤ 1000), spread evenly
# across daylight hours and skipped entirely while the sun is below the
# horizon. The coordinator wakes every SCAN_INTERVAL_CHECK to re-evaluate,
# but only performs an HTTP request when the adaptive interval has elapsed.
SUN_ENTITY_ID: Final = "sun.sun"
DAILY_CALL_BUDGET: Final = 32
SCAN_INTERVAL_CHECK: Final = timedelta(minutes=5)
# Used only when sun.sun is unavailable; 24h / 45min ≈ 32 keeps us in budget.
FALLBACK_INTERVAL: Final = timedelta(minutes=45)

# System Types
SYSTEM_TYPE_PV: Final = 1
SYSTEM_TYPE_STORAGE: Final = 2
SYSTEM_TYPE_PV_STORAGE: Final = 3

# ECU Types
ECU_TYPE_STANDARD: Final = 0
ECU_TYPE_METER: Final = 1
ECU_TYPE_STORAGE: Final = 2

# Status Light Colors
STATUS_GREEN: Final = "green"
STATUS_YELLOW: Final = "yellow"
STATUS_RED: Final = "red"
STATUS_GREY: Final = "grey"

# Energy Levels
ENERGY_LEVEL_MINUTELY: Final = "minutely"
ENERGY_LEVEL_HOURLY: Final = "hourly"
ENERGY_LEVEL_DAILY: Final = "daily"
ENERGY_LEVEL_MONTHLY: Final = "monthly"
ENERGY_LEVEL_YEARLY: Final = "yearly"

# Manufacturer
MANUFACTURER: Final = "APsystems"

# Device Models
MODEL_ECU: Final = "ECU"
MODEL_ECU_METER: Final = "ECU+Meter"
MODEL_ECU_STORAGE: Final = "ECU+Storage"
MODEL_INVERTER: Final = "Inverter"
MODEL_STORAGE: Final = "Storage"

# API Response Codes (from APsystems documentation Annex 1)
API_SUCCESS: Final = "0"
API_ERROR_CODES: Final = {
    "0": "Success",
    "1000": "Data exception",
    "1001": "No data",
    "2000": "Application account exception",
    "2001": "Invalid application account",
    "2002": "The application account is not authorized",
    "2003": "Application account authorization expires",
    "2004": "The application account has no permission",
    "2005": "The access limit of the application account was exceeded",
    "3000": "Access token exception",
    "3001": "Missing Access token",
    "3002": "Unable to verify Access token",
    "3003": "Access token timeout",
    "3004": "Refresh token timeout",
    "4000": "Request parameter exception",
    "4001": "Invalid request parameter",
    "5000": "Internal server exception",
    "6000": "Communication exception",
    "7000": "Server access restriction exception",
    "7001": "Server access limit exceeded",
    "7002": "Too many requests, please request later",
    "7003": "The system is busy, please request later",
}
