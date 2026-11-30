"""Observed hardware metadata; never infer protocol support from a vendor."""
import json
import re
from pathlib import Path

BUILTIN = {'34:E8:94': 'TP-Link', '80:CA:4B': 'Gongjin Electronics'}
PREFIX = re.compile(r'(?:[0-9A-F]{2}:){2}[0-9A-F]{2}')
MAC = re.compile(r'(?:[0-9A-F]{2}:){5}[0-9A-F]{2}')


def load_vendors(path=None):
    vendors = dict(BUILTIN)
    if path:
        raw = json.loads(Path(path).read_text())
        if not isinstance(raw, dict):
            raise ValueError('Vendor map must be an object')
        for prefix, name in raw.items():
            if not PREFIX.fullmatch(prefix.upper()) or not isinstance(name, str) or not name.strip() or len(name) > 100:
                raise ValueError('Invalid vendor mapping')
            vendors[prefix.upper()] = name.strip()
    return vendors


def describe(row, backend, vendors=None):
    mac = row['mac'].upper()
    vendor = None
    if MAC.fullmatch(mac) and not (int(mac[:2], 16) & 3):
        vendor = (BUILTIN if vendors is None else vendors).get(mac[:8])
    fields = ('chipset', 'firmware', 'role', 'tei', 'tx', 'rx')
    return {'oui_vendor': vendor, 'chipset_observed': row.get('chipset'),
            'backend': backend, 'capabilities': {k: row.get(k) is not None for k in fields}}
