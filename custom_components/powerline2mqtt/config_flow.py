"""Configure a Powerline2MQTT collector companion."""
import voluptuous as vol
import aiohttp
from .aggregate_data import endpoint
from .coordinator import fetch_summary
from homeassistant import config_entries
from .const import DOMAIN, CONF_NODE, CONF_TIMEOUT
from .health import valid_node


class PowerlineConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up an existing MQTT collector by node ID."""
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            url = user_input.get('aggregate_url', '').strip()
            if url:
                try:
                    url = endpoint(url)
                except ValueError:
                    errors['aggregate_url'] = 'invalid_url'
                else:
                    await self.async_set_unique_id('aggregate:' + url)
                    self._abort_if_unique_id_configured()
                    try:
                        await fetch_summary(self.hass, url)
                    except (aiohttp.ClientError, TimeoutError, ValueError, OSError, RecursionError):
                        errors['base'] = 'cannot_connect'
                    else:
                        return self.async_create_entry(title='Powerline2MQTT aggregate', data={'aggregate_url': url})
                return self._show_user(errors, user_input)
            node = user_input[CONF_NODE].strip()
            if valid_node(node):
                await self.async_set_unique_id(node)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Powerline2MQTT ({node})",
                    data={**user_input, CONF_NODE: node},
                )
            errors[CONF_NODE] = "invalid_node"
        return self._show_user(errors, user_input)

    def _show_user(self, errors, user_input=None):
        values = user_input or {}
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Optional('aggregate_url', default=values.get('aggregate_url', '')): str,
                vol.Required(CONF_NODE, default=values.get(CONF_NODE, "pi5")): str,
                vol.Required(CONF_TIMEOUT, default=values.get(CONF_TIMEOUT, 180)): vol.All(vol.Coerce(int), vol.Range(min=30, max=10800)),
            }),
            errors=errors,
        )
