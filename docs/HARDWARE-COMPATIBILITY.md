# Hardware compatibility and reporting

| Family | Evidence | Status |
| --- | --- | --- |
| TP-Link / QCA7420 | Previously observed by direct HomePlug collector | Environment-specific |
| Strong | Previously observed through FRITZ!Box | Experimental |
| Gongjin | OUI observed; OEM, not necessarily retail brand | Identity only |
| Devolo dLAN, AVM FRITZ!Powerline, NETGEAR, D-Link, Zyxel | Model/revision reports requested | Unverified here |
| G.hn (including Devolo Magic) | No backend | Unsupported |

Report retail model, hardware revision, firmware, backend, observed chipset, available fields and sanitized fixture. Do not include passwords, network keys or real MAC suffixes. Preserve fixture structure. An OUI identifies an address allocation, not necessarily a device brand; chipset and protocol are never inferred from OUI. A non-null capability flag indicates an observed field, not guaranteed support or a valid nonzero rate.

Optional `POWERLINE_HARDWARE_DIAGNOSTICS=true` adds three MQTT-discovered diagnostic sensors (observed OUI vendor, backend, observed chipset). Existing IDs are preserved. Optional `POWERLINE_VENDOR_MAP` points at a mounted JSON object mapping verified 24-bit MAC prefixes to labels. No external lookup or automatic download is performed. Unknown vendors stay unknown. If disabling diagnostics, remove only the corresponding retained discovery entries if needed.

Backend registry currently includes the existing HomePlug and FRITZ!Box implementations. No new protocol is claimed. HAOS source is synchronized; these new environment variables are not exposed in the HAOS configuration UI by this change.

## Offline multi-collector aggregation

Capture `/api/v1/topology` locally from each enabled collector and transfer the JSON files securely to one host. Run `python3 -m powerline2mqtt.aggregate --max-age 180 pi1.json pi2.json`. Snapshots must be fresh, recent and use distinct node IDs. MAC observations are grouped, with collector and backend provenance retained; directional link observations are not averaged or deduplicated. MAC grouping does not prove that two observations refer to the same physical device. No remote endpoint is exposed or automatically queried. This is offline aggregation, not a live distributed service.
