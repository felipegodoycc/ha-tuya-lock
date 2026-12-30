"""Expose video locks through the official Tuya connection."""

from homeassistant.components.tuya.entity import TuyaEntity
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr

DOMAIN = "tuya_lock"
CONF_DOOR_SENSOR = "door_sensor"
CONF_ACCESS_ID = "access_id"
CONF_ACCESS_SECRET = "access_secret"
CONF_PIN = "pin"
PLATFORMS = (
    Platform.SENSOR, Platform.BINARY_SENSOR, Platform.EVENT, Platform.LOCK, Platform.CAMERA
)


async def async_setup_entry(hass, entry):
    entries = hass.config_entries.async_entries("tuya")
    loaded = [e for e in entries if e.state is ConfigEntryState.LOADED]
    if not loaded:
        raise ConfigEntryNotReady("Waiting for Tuya")

    locks = []
    for source in loaded:
        manager = source.runtime_data.manager
        for device in manager.device_map.values():
            if device.category == "videolock":
                if manager.mq is None or manager.mq.client is None:
                    raise ConfigEntryNotReady("Waiting for Tuya MQTT")
                locks.append((source, device))

    for source, device in locks:
        mq = source.runtime_data.manager.mq
        device.set_up = True
        if all(existing is not device for existing in mq.device):
            mq.subscribe_device(device.id, device)

    @callback
    def reload_locks():
        hass.config_entries.async_schedule_reload(entry.entry_id)

    for source in entries:
        entry.async_on_unload(source.async_on_state_change(reload_locks))

    entry.runtime_data = locks
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass, entry):
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


def use_tuya_device(entity, hass, source):
    """Put the entity on the device that Tuya already registered."""
    entity._attr_device_info = None
    entity.device_entry = dr.async_get(hass).async_get_device_by_identifier(
        ("tuya", entity.device.id), source.entry_id
    )


class LockEntity(TuyaEntity):
    """Use the device already registered by Tuya."""

    def __init__(self, hass, source, device, description):
        super().__init__(device, source.runtime_data.manager, description)
        use_tuya_device(self, hass, source)
