"""Bolt reported by the lock, and door from a sensor the user chooses."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass, BinarySensorEntity, BinarySensorEntityDescription,
)
from homeassistant.const import STATE_OFF, STATE_ON
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_state_change_event

from . import CONF_DOOR_SENSOR, LockEntity

BOLT_CODE = "closed_opened"
BOLT = BinarySensorEntityDescription(
    key="bolt", translation_key="bolt", device_class=BinarySensorDeviceClass.LOCK
)
DOOR = BinarySensorEntityDescription(
    key="door", translation_key="door", device_class=BinarySensorDeviceClass.DOOR
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        Bolt(hass, source, device, BOLT)
        for source, device in entry.runtime_data
        if BOLT_CODE in device.status_range
    )
    # shortcut: one door sensor, so one lock; make it per lock if someone has several.
    if len(entry.runtime_data) == 1 and (sensor := entry.options.get(CONF_DOOR_SENSOR)):
        async_add_entities([Door(hass, *entry.runtime_data[0], DOOR, sensor)])


class Bolt(LockEntity, BinarySensorEntity):
    """The lock calls it closed/opened, but it does not see the door itself."""

    @property
    def is_on(self):
        # Real locks send "opened" even when their own range does not list it.
        return {"closed": False, "open": True, "opened": True}.get(
            self.device.status.get(BOLT_CODE)
        )


class Door(LockEntity, BinarySensorEntity):
    """Follow the chosen sensor, also while the lock is offline."""

    def __init__(self, hass, source, device, description, sensor):
        super().__init__(hass, source, device, description)
        self.sensor = sensor

    async def async_added_to_hass(self):
        await super().async_added_to_hass()

        @callback
        def update(event):
            self.async_write_ha_state()

        self.async_on_remove(async_track_state_change_event(self.hass, self.sensor, update))

    @property
    def available(self):
        state = self.hass.states.get(self.sensor)
        return state is not None and state.state in (STATE_ON, STATE_OFF)

    @property
    def is_on(self):
        return self.hass.states.is_state(self.sensor, STATE_ON)
