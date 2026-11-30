"""No endpoint addresses, MAC addresses, raw payloads or credentials."""
async def async_get_config_entry_diagnostics(hass, entry):
    if 'aggregate_url' not in entry.data:
        return {'mode': 'mqtt_watchdog', 'stale_after': entry.data.get('stale_after')}
    coordinator = entry.runtime_data
    return {'mode': 'aggregate', 'last_update_success': coordinator.last_update_success,
            'summary': dict(coordinator.data or {}) if coordinator.last_update_success else None}
