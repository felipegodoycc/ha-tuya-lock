"""Live video of the lock, with the camera of the official Tuya integration."""

from homeassistant.components.tuya.camera import (
    TuyaCameraEntity, TuyaCameraEntityDescription, get_default_definition,
)

from . import use_tuya_device

# Disabled by default: each view wakes the lock and uses its battery.
CAMERA = TuyaCameraEntityDescription(key="camera", entity_registry_enabled_default=False)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(LockCamera(hass, source, device) for source, device in entry.runtime_data)


class LockCamera(TuyaCameraEntity):
    _last_image = None

    def __init__(self, hass, source, device):
        super().__init__(
            device, source.runtime_data.manager, CAMERA, get_default_definition(device)
        )
        use_tuya_device(self, hass, source)

    async def async_camera_image(self, width=None, height=None):
        """Dashboards ask for this every few seconds, so never start the camera for it."""
        if self.stream and self.stream.available and self.stream.outputs():
            image = await self.stream.async_get_image(width, height)
            self._last_image = image or self._last_image
        return self._last_image
