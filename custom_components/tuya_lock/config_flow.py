"""Confirm setup of Tuya Lock and choose the door sensor."""

import voluptuous as vol

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.config_entries import (
    ConfigEntryState, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from . import CONF_DOOR_SENSOR, DOMAIN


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
        if user_input is not None:
            return self.async_create_entry(data=user_input)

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
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(schema, entry.options),
        )
