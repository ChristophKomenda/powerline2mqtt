"""Configure a Powerline2MQTT collector companion."""
import voluptuous as vol
from homeassistant import config_entries
from .const import DOMAIN, CONF_NODE, CONF_TIMEOUT
from .health import valid_node


class PowerlineConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up an existing MQTT collector by node ID."""
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            node = user_input[CONF_NODE].strip()
            if valid_node(node):
                await self.async_set_unique_id(node)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Powerline2MQTT ({node})",
                    data={**user_input, CONF_NODE: node},
                )
            errors[CONF_NODE] = "invalid_node"
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_NODE, default="pi5"): str,
                vol.Required(CONF_TIMEOUT, default=180): vol.All(vol.Coerce(int), vol.Range(min=30, max=10800)),
            }),
            errors=errors,
        )
