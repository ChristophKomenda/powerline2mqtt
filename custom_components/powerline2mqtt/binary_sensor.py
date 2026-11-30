"""Collector freshness watchdog, complementary to MQTT discovery."""
from datetime import timedelta
from homeassistant.components import mqtt
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_point_in_utc_time
from homeassistant.util import dt as dt_util
from .const import DOMAIN, CONF_NODE, CONF_TIMEOUT
from .health import successful_poll
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .sensor import aggregate_device


async def async_setup_entry(hass, entry, async_add_entities):
    """Add one independent watchdog per collector."""
    if 'aggregate_url' in entry.data:
        async_add_entities([AggregateProblem(entry.runtime_data, entry)])
    else:
        async_add_entities([CollectorWatchdog(entry)])


class CollectorWatchdog(BinarySensorEntity):
    """Report offline or stale successful scans without duplicating MQTT entities."""
    _attr_has_entity_name = True
    _attr_name = "Collector stale"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_should_poll = False
    _attr_is_on = None

    def __init__(self, entry):
        self._node = entry.data[CONF_NODE]
        self._timeout = entry.data[CONF_TIMEOUT]
        self._attr_unique_id = f"{self._node}_collector_stale"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._node)},
            name=f"Powerline2MQTT watchdog ({self._node})",
            manufacturer="Powerline2MQTT",
        )
        self._online = None
        self._last = None
        self._cancel = None

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        base = f"powerline2mqtt/{self._node}"
        self.async_on_remove(self._cancel_timer)
        for topic, handler in ((f"{base}/availability", self._availability), (f"{base}/bridge/state", self._state)):
            unsubscribe = await mqtt.async_subscribe(self.hass, topic, handler, qos=1)
            self.async_on_remove(unsubscribe)
        self._refresh()

    @callback
    def _cancel_timer(self):
        if self._cancel is not None:
            self._cancel()
            self._cancel = None

    @callback
    def _availability(self, message):
        if message.payload not in ("online", "offline"):
            return
        self._online = message.payload == "online"
        self._refresh()

    @callback
    def _state(self, message):
        stamp = successful_poll(message.payload)
        if stamp is None or stamp > dt_util.utcnow() + timedelta(seconds=5):
            return
        if self._last is None or stamp > self._last:
            self._last = stamp
        self._refresh()

    @callback
    def _expired(self, _now):
        self._cancel = None
        self._refresh()

    @callback
    def _refresh(self):
        self._cancel_timer()
        now = dt_util.utcnow()
        if self._online is False:
            self._attr_is_on = True
        elif self._last is not None:
            deadline = self._last + timedelta(seconds=self._timeout)
            self._attr_is_on = deadline <= now
            if not self._attr_is_on:
                self._cancel = async_track_point_in_utc_time(self.hass, self._expired, deadline)
        else:
            self._attr_is_on = None
        self.async_write_ha_state()


class AggregateProblem(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_name = 'Collector health problem'
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_unique_id = f'{entry.entry_id}_aggregate_problem'
        self._attr_device_info = aggregate_device(entry)

    @property
    def is_on(self):
        return self.coordinator.data['unavailable_collectors'] > 0
