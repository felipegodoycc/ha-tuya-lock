"""Lock that shows its state and can be opened with a PIN. It can not be locked."""

import hmac
import time

from homeassistant.components.lock import LockEntity as HaLockEntity, LockEntityDescription
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from . import CONF_ACCESS_ID, CONF_PIN, DOMAIN, LockEntity
from .binary_sensor import BOLT_CODE
from .event import read_unlock
from .remote import RemoteApi, RemoteError

LOCK = LockEntityDescription(
    key="lock", translation_key="lock", entity_registry_enabled_default=False
)
MAX_FAILURES = 5
BLOCK_SECONDS = 300


async def async_setup_entry(hass, entry, async_add_entities):
    # The keys were checked for one lock, so never use them if there are more.
    if CONF_ACCESS_ID in entry.options and len(entry.runtime_data) == 1:
        async_add_entities([RemoteLock(hass, *entry.runtime_data[0], entry.options)])


class RemoteLock(LockEntity, HaLockEntity):
    _attr_code_format = r"^\d{6,8}$"

    def __init__(self, hass, source, device, options):
        super().__init__(hass, source, device, LOCK)
        self._api = RemoteApi(hass, source, options)
        self._pin = options[CONF_PIN]
        self._failures = 0
        self._blocked_until = 0.0

    @property
    def is_locked(self):
        return {"closed": True, "open": False, "opened": False}.get(
            self.device.status.get(BOLT_CODE)
        )

    async def _process_device_update(self, updated_status_properties, dp_timestamps):
        if unlock := read_unlock(self.device, updated_status_properties):
            self._attr_changed_by = " ".join(str(part) for part in unlock if part is not None)
        return True

    async def async_lock(self, **kwargs):
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="cannot_lock")

    async def async_unlock(self, **kwargs):
        if time.monotonic() < self._blocked_until:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="blocked")
        if not hmac.compare_digest(kwargs.get("code", "").encode(), self._pin.encode()):
            self._failures += 1
            if self._failures >= MAX_FAILURES:
                self._failures = 0
                self._blocked_until = time.monotonic() + BLOCK_SECONDS
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="wrong_pin")
        self._failures = 0
        try:
            await self._api.async_open(self.device.id)
        except RemoteError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="open_failed",
                translation_placeholders={"error": str(err)},
            ) from err
