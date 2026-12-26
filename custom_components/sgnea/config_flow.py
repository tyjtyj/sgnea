"""Config flow for SGNEA NowCast."""

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import AREAS, CONF_AREA, DEFAULT_NAME, DOMAIN


class SgneaConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SGNEA NowCast."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Handle the initial step: pick a location from the dropdown."""
        if user_input is not None:
            area = user_input[CONF_AREA]
            await self.async_set_unique_id(area.lower().replace(" ", "_"))
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input.get(CONF_NAME) or DEFAULT_NAME,
                data={
                    CONF_NAME: user_input.get(CONF_NAME) or DEFAULT_NAME,
                    CONF_AREA: area,
                },
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_AREA): SelectSelector(
                    SelectSelectorConfig(
                        options=AREAS,
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Optional(CONF_NAME, default=DEFAULT_NAME): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)
