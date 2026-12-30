"""Lock door contact and bolt."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription,
)

from . import LockEntity

# Disabled by default: what these report is not verified on a real lock yet.
SENSORS = {
    BinarySensorEntityDescription(
        key="closed_opened",
        translation_key="door",
        device_class=BinarySensorDeviceClass.DOOR,
        entity_registry_enabled_default=False,
    ): {"closed": False, "open": True, "opened": True},
    # True means unlocked, which is also what "on" means for this device class.
    BinarySensorEntityDescription(
        key="lock_motor_state",
        translation_key="bolt",
        device_class=BinarySensorDeviceClass.LOCK,
        entity_registry_enabled_default=False,
    ): {False: False, True: True},
}


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        LockBinarySensor(hass, source, device, description)
        for source, device in entry.runtime_data
        for description in SENSORS
        if description.key in device.status_range
    )


class LockBinarySensor(LockEntity, BinarySensorEntity):
    @property
    def is_on(self):
        value = self.device.status.get(self.entity_description.key)
        return SENSORS[self.entity_description].get(value)
