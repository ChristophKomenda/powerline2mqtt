"""Aggregate-only sensors; individual adapters remain MQTT-discovered."""
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN

FIELDS = {
    'collectors': 'Configured collectors',
    'fresh_collectors': 'Fresh collectors',
    'unavailable_collectors': 'Unavailable collectors',
    'observed_adapters': 'Observed unique adapters',
    'link_observations': 'Link observations',
    'topology_changes': 'Topology changes (session)',
}


def aggregate_device(entry):
    return DeviceInfo(identifiers={(DOMAIN, f'aggregate_{entry.entry_id}')},
                      name='Powerline2MQTT aggregate', manufacturer='Powerline2MQTT')


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = entry.runtime_data
    async_add_entities([AggregateSensor(coordinator, entry, key, name)
                        for key, name in FIELDS.items()])


class AggregateSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry, key, name):
        super().__init__(coordinator)
        self.key = key
        self._attr_name = name
        self._attr_unique_id = f'{entry.entry_id}_aggregate_{key}'
        self._attr_device_info = aggregate_device(entry)

    @property
    def native_value(self):
        return self.coordinator.data[self.key]
