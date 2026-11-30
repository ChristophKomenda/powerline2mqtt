"""Validate the aggregate API and expose privacy-preserving summary data."""
import ipaddress
import re
from urllib.parse import urlsplit

NODE = re.compile(r'[A-Za-z0-9_-]{1,64}')
LIMIT = 2 * 1024 * 1024


def endpoint(value):
    p = urlsplit(value.strip())
    if (p.scheme != 'http' or not p.hostname or p.username or p.password
            or p.query or p.fragment or p.path != '/api/v1/aggregate'
            or not p.port or not ipaddress.ip_address(p.hostname).is_loopback):
        raise ValueError('Expected explicit loopback aggregate URL')
    host = ipaddress.ip_address(p.hostname).compressed
    if ':' in host:
        host = f'[{host}]'
    return f'http://{host}:{p.port}/api/v1/aggregate'


def summarize(data):
    if not isinstance(data, dict):
        raise ValueError('Invalid aggregate')
    status = data.get('collector_status')
    collectors = data.get('collectors')
    devices, links = data.get('devices'), data.get('links')
    if not isinstance(status, dict) or not 1 <= len(status) <= 32:
        raise ValueError('Invalid collector status')
    if not isinstance(collectors, list) or any(not isinstance(n, str) for n in collectors):
        raise ValueError('Invalid collectors')
    if len(collectors) != len(set(collectors)):
        raise ValueError('Duplicate collectors')
    for rows in (devices, links):
        if not isinstance(rows, list) or len(rows) > 131072 or any(not isinstance(r, dict) for r in rows):
            raise ValueError('Invalid observations')
    fresh = set()
    changes = 0
    for node, row in status.items():
        if not isinstance(node, str) or not NODE.fullmatch(node) or not isinstance(row, dict):
            raise ValueError('Invalid collector')
        count = row.get('topology_changes')
        if type(row.get('fresh')) is not bool or type(count) is not int or count < 0:
            raise ValueError('Invalid collector counters')
        changes += count
        if row['fresh']:
            fresh.add(node)
    if fresh != set(collectors):
        raise ValueError('Inconsistent collector freshness')
    return {'collectors': len(status), 'fresh_collectors': len(fresh),
            'unavailable_collectors': len(status) - len(fresh),
            'observed_adapters': len(devices), 'link_observations': len(links),
            'topology_changes': changes}
