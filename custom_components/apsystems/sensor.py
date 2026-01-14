"""Sensor platform for APsystems."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import logging
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfFrequency,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN,
    ECU_TYPE_METER,
    ECU_TYPE_STORAGE,
    MANUFACTURER,
    MODEL_ECU,
    MODEL_ECU_METER,
    MODEL_ECU_STORAGE,
    MODEL_INVERTER,
    STATUS_GREEN,
    STATUS_GREY,
    STATUS_RED,
    STATUS_YELLOW,
)
from .coordinator import APsystemsCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass
class APsystemsSensorEntityDescription(SensorEntityDescription):
    """Describes APsystems sensor entity."""

    value_fn: Callable[[dict[str, Any]], StateType] | None = None
    attr_fn: Callable[[dict[str, Any]], dict[str, Any]] | None = None


# System-level sensor descriptions
SYSTEM_SENSORS: tuple[APsystemsSensorEntityDescription, ...] = (
    APsystemsSensorEntityDescription(
        key="status",
        name="Status",
        icon="mdi:traffic-light",
        value_fn=lambda data: {
            1: STATUS_GREEN,
            2: STATUS_YELLOW,
            3: STATUS_RED,
            4: STATUS_GREY,
        }.get(data.get("details", {}).get("light"), "unknown"),
    ),
    APsystemsSensorEntityDescription(
        key="energy_today",
        name="Energy Today",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("today", 0),
    ),
    APsystemsSensorEntityDescription(
        key="energy_month",
        name="Energy This Month",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("month", 0),
    ),
    APsystemsSensorEntityDescription(
        key="energy_year",
        name="Energy This Year",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("year", 0),
    ),
    APsystemsSensorEntityDescription(
        key="energy_lifetime",
        name="Energy Lifetime",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("lifetime", 0),
        attr_fn=lambda data: {
            "capacity_kw": data.get("details", {}).get("capacity"),
            "timezone": data.get("details", {}).get("timezone"),
        },
    ),
)

# ECU-level sensor descriptions
ECU_SENSORS: tuple[APsystemsSensorEntityDescription, ...] = (
    APsystemsSensorEntityDescription(
        key="energy_today",
        name="Energy Today",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("today", 0),
    ),
    APsystemsSensorEntityDescription(
        key="energy_month",
        name="Energy This Month",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("month", 0),
    ),
    APsystemsSensorEntityDescription(
        key="energy_year",
        name="Energy This Year",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("year", 0),
    ),
    APsystemsSensorEntityDescription(
        key="energy_lifetime",
        name="Energy Lifetime",
        device_class=SensorDeviceClass.ENERGY,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.TOTAL_INCREASING,
        suggested_display_precision=2,
        value_fn=lambda data: data.get("summary", {}).get("lifetime", 0),
    ),
    APsystemsSensorEntityDescription(
        key="current_power",
        name="Current Power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.get("current_power"),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up APsystems sensor based on a config entry."""
    coordinator: APsystemsCoordinator = hass.data[DOMAIN][entry.entry_id]
    
    entities: list[SensorEntity] = []
    
    # Add system-level sensors
    for description in SYSTEM_SENSORS:
        entities.append(
            APsystemsSystemSensor(
                coordinator=coordinator,
                description=description,
            )
        )
    
    # Add ECU-level sensors
    ecus = coordinator.data.get("ecus", [])
    for ecu in ecus:
        ecu_id = ecu.get("id")
        if not ecu_id:
            continue
        
        for description in ECU_SENSORS:
            entities.append(
                APsystemsECUSensor(
                    coordinator=coordinator,
                    description=description,
                    ecu_id=ecu_id,
                    ecu_data=ecu,
                )
            )
    
    async_add_entities(entities)


class APsystemsSystemSensor(CoordinatorEntity[APsystemsCoordinator], SensorEntity):
    """Representation of an APsystems system sensor."""

    entity_description: APsystemsSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APsystemsCoordinator,
        description: APsystemsSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        
        system_id = coordinator.system_id
        self._attr_unique_id = f"{system_id}_{description.key}"
        
        # Set device info
        self._attr_device_info = {
            "identifiers": {(DOMAIN, system_id)},
            "name": coordinator.data.get("details", {}).get("name", "APsystems Solar"),
            "manufacturer": MANUFACTURER,
            "model": "Solar System",
            "sw_version": coordinator.data.get("details", {}).get("version"),
        }

    @property
    def native_value(self) -> StateType:
        """Return the state of the sensor."""
        if self.entity_description.value_fn:
            return self.entity_description.value_fn(self.coordinator.data)
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes."""
        if self.entity_description.attr_fn:
            return self.entity_description.attr_fn(self.coordinator.data)
        return None

    @property
    def icon(self) -> str | None:
        """Return the icon based on status."""
        if self.entity_description.key == "status":
            status = self.native_value
            if status == STATUS_GREEN:
                return "mdi:check-circle"
            if status == STATUS_YELLOW:
                return "mdi:alert-circle"
            if status == STATUS_RED:
                return "mdi:close-circle"
            if status == STATUS_GREY:
                return "mdi:minus-circle"
        return self.entity_description.icon


class APsystemsECUSensor(CoordinatorEntity[APsystemsCoordinator], SensorEntity):
    """Representation of an APsystems ECU sensor."""

    entity_description: APsystemsSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APsystemsCoordinator,
        description: APsystemsSensorEntityDescription,
        ecu_id: str,
        ecu_data: dict[str, Any],
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self.ecu_id = ecu_id
        
        self._attr_unique_id = f"{ecu_id}_{description.key}"
        
        # Determine ECU model based on type
        ecu_info = ecu_data.get("info", {})
        ecu_type = ecu_info.get("ecuType", 0)
        
        if ecu_type == ECU_TYPE_METER:
            model = MODEL_ECU_METER
        elif ecu_type == ECU_TYPE_STORAGE:
            model = MODEL_ECU_STORAGE
        else:
            model = MODEL_ECU
        
        # Set device info
        self._attr_device_info = {
            "identifiers": {(DOMAIN, ecu_id)},
            "name": f"ECU {ecu_id}",
            "manufacturer": MANUFACTURER,
            "model": model,
            "via_device": (DOMAIN, coordinator.system_id),
        }

    @property
    def native_value(self) -> StateType:
        """Return the state of the sensor."""
        # Find the ECU data in coordinator data
        ecus = self.coordinator.data.get("ecus", [])
        ecu_data = next((ecu for ecu in ecus if ecu.get("id") == self.ecu_id), None)
        
        if ecu_data and self.entity_description.value_fn:
            return self.entity_description.value_fn(ecu_data)
        
        return None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Return extra attributes."""
        ecus = self.coordinator.data.get("ecus", [])
        ecu_data = next((ecu for ecu in ecus if ecu.get("id") == self.ecu_id), None)
        
        if ecu_data and self.entity_description.attr_fn:
            return self.entity_description.attr_fn(ecu_data)
        
        return None
