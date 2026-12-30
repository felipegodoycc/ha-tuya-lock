"""Lock door contact."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription,
)

from . import LockEntity

DOOR = BinarySensorEntityDescription(
    key="closed_opened",
    translation_key="door",
    device_class=BinarySensorDeviceClass.DOOR,
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        Door(hass, source, device, DOOR)
        for source, device in entry.runtime_data
        if DOOR.key in device.status_range
    )


class Door(LockEntity, BinarySensorEntity):
    @property
    def is_on(self):
        # Real locks send "opened" even when their own range does not list it.
        return {"closed": False, "open": True, "opened": True}.get(
            self.device.status.get(DOOR.key)
        )
