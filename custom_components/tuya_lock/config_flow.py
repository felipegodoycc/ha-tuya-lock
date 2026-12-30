"""Confirm setup of Tuya Lock."""

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from . import DOMAIN


class TuyaLockConfigFlow(ConfigFlow, domain=DOMAIN):
    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        if user_input is None:
            return self.async_show_form(step_id="user")
        return self.async_create_entry(title="Tuya Lock", data={})
