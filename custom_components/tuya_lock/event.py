"""Events from individual Tuya reports."""

from homeassistant.components.event import (
    DoorbellEventType, EventDeviceClass, EventEntity, EventEntityDescription,
)

from . import LockEntity

METHODS = [
    "fingerprint", "password", "card", "face", "hand", "eye", "temporary",
    "key", "phone_remote", "voice_remote", "dynamic",
]
UNLOCKS = {f"unlock_{method}": method for method in METHODS}
ALARMS = [
    "wrong_finger", "wrong_password", "wrong_card", "wrong_face", "tongue_bad",
    "tongue_not_out", "unclosed_time", "key_in", "too_hot", "low_battery",
]


def is_dump(updated):
    """Several unlock methods at once are a full state dump, with old values."""
    return len(UNLOCKS.keys() & set(updated)) > 1


class Unlock(LockEntity, EventEntity):
    codes = {*UNLOCKS, "open_inside"}
    description = EventEntityDescription(
        key="unlock", translation_key="unlock", event_types=[*METHODS, "inside"]
    )

    async def _process_device_update(self, updated_status_properties, dp_timestamps):
        status = self.device.status
        matches = self.codes.intersection(updated_status_properties)
        if status.get("open_inside") is not True:
            matches.discard("open_inside")
        if len(matches) != 1:  # none, or a dump (see is_dump)
            return False
        code = matches.pop()
        if code == "open_inside":
            self._trigger_event("inside")
        elif type(user_id := status.get(code)) is int:
            self._trigger_event(UNLOCKS[code], {"user_id": user_id})
        else:
            return False
        return True


class Alarm(LockEntity, EventEntity):
    codes = {"alarm_lock", "hijack"}
    description = EventEntityDescription(
        key="alarm", translation_key="alarm", event_types=[*ALARMS, "hijack", "other"]
    )

    async def _process_device_update(self, updated_status_properties, dp_timestamps):
        status = self.device.status
        if "hijack" in updated_status_properties and status.get("hijack") is True:
            self._trigger_event("hijack")
        elif "alarm_lock" in updated_status_properties and not is_dump(updated_status_properties):
            value = status.get("alarm_lock")
            if value in ALARMS:
                self._trigger_event(value)
            else:
                self._trigger_event("other", {"code": value})
        else:
            return False
        return True


class Doorbell(LockEntity, EventEntity):
    codes = {"doorbell"}
    description = EventEntityDescription(
        key="doorbell", translation_key="doorbell",
        device_class=EventDeviceClass.DOORBELL, event_types=[DoorbellEventType.RING],
    )

    async def _process_device_update(self, updated_status_properties, dp_timestamps):
        if (
            "doorbell" not in updated_status_properties
            or self.device.status.get("doorbell") is not True
            or is_dump(updated_status_properties)
        ):
            return False
        self._trigger_event(DoorbellEventType.RING)
        return True


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        cls(hass, source, device, cls.description)
        for source, device in entry.runtime_data
        for cls in (Unlock, Alarm, Doorbell)
        if not cls.codes.isdisjoint(device.status_range)
    )
