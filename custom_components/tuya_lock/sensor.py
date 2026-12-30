"""Lock battery."""

from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass,
)
from homeassistant.const import PERCENTAGE, EntityCategory

from . import LockEntity

BATTERY = SensorEntityDescription(
    key="residual_electricity",
    translation_key="battery",
    device_class=SensorDeviceClass.BATTERY,
    native_unit_of_measurement=PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
    entity_category=EntityCategory.DIAGNOSTIC,
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        Battery(hass, source, device, BATTERY)
        for source, device in entry.runtime_data
        if BATTERY.key in device.status_range
    )


class Battery(LockEntity, SensorEntity):
    @property
    def native_value(self):
        value = self.device.status.get(BATTERY.key)
        return value if type(value) is int and value != -1 else None
