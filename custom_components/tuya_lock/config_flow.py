"""Confirm setup of Tuya Lock and choose its options."""

import re

import voluptuous as vol

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.config_entries import (
    ConfigEntryState, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector, EntitySelectorConfig, TextSelector, TextSelectorConfig, TextSelectorType,
)

from . import CONF_ACCESS_ID, CONF_ACCESS_SECRET, CONF_DOOR_SENSOR, CONF_PIN, DOMAIN
from .remote import RemoteApi, RemoteError

REMOTE_KEYS = (CONF_ACCESS_ID, CONF_ACCESS_SECRET, CONF_PIN)
HIDDEN = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
REMOTE_SCHEMA = vol.Schema({
    vol.Optional(CONF_ACCESS_ID): TextSelector(),
    vol.Optional(CONF_ACCESS_SECRET): HIDDEN,
    vol.Optional(CONF_PIN): HIDDEN,
})


class TuyaLockConfigFlow(ConfigFlow, domain=DOMAIN):
    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return TuyaLockOptionsFlow()

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Tuya Lock", data={})


class TuyaLockOptionsFlow(OptionsFlowWithReload):
    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        entry = self.config_entry
        if entry.state is not ConfigEntryState.LOADED:
            return self.async_abort(reason="not_loaded")
        if len(entry.runtime_data) != 1:
            return self.async_abort(reason="one_lock_only")
        return self.async_show_menu(step_id="init", menu_options=["door", "remote"])

    def _save(self, keys, values):
        """Replace only the options of this step."""
        kept = {k: v for k, v in self.config_entry.options.items() if k not in keys}
        return self.async_create_entry(data=kept | values)

    async def async_step_door(self, user_input=None) -> ConfigFlowResult:
        entry = self.config_entry
        if user_input is not None:
            return self._save((CONF_DOOR_SENSOR,), user_input)

        own = er.async_entries_for_config_entry(er.async_get(self.hass), entry.entry_id)
        schema = vol.Schema({
            vol.Optional(CONF_DOOR_SENSOR): EntitySelector(EntitySelectorConfig(
                domain="binary_sensor",
                device_class=[
                    BinarySensorDeviceClass.DOOR,
                    BinarySensorDeviceClass.OPENING,
                    BinarySensorDeviceClass.WINDOW,
                ],
                exclude_entities=[entity.entity_id for entity in own],
            ))
        })
        return self.async_show_form(
            step_id="door",
            data_schema=self.add_suggested_values_to_schema(schema, entry.options),
        )

    async def async_step_remote(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            values = {k: v.strip() for k, v in user_input.items() if v.strip()}
            if not values:
                return self._save(REMOTE_KEYS, {})
            if len(values) != len(REMOTE_KEYS):
                errors["base"] = "all_or_nothing"
            elif not re.fullmatch(r"[0-9]{6,8}", values[CONF_PIN]):
                errors[CONF_PIN] = "bad_pin"
            else:
                source, device = self.config_entry.runtime_data[0]
                try:
                    if await RemoteApi(self.hass, source, values).async_can_open(device.id):
                        return self._save(REMOTE_KEYS, values)
                    errors["base"] = "not_supported"
                except RemoteError:
                    errors["base"] = "cannot_connect"
        # The saved keys are never sent back to the browser.
        return self.async_show_form(step_id="remote", data_schema=REMOTE_SCHEMA, errors=errors)
