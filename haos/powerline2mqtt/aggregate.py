"""Offline aggregation of exported snapshots; retain collector provenance."""
import argparse
import json
import math
import time
from pathlib import Path
from .hardware import MAC


def merge_snapshots(snapshots, max_age=180, now=None):
    now = time.time() if now is None else now
    if not math.isfinite(max_age) or max_age <= 0:
        raise ValueError('max_age must be positive')
    latest = {}
    for snap in snapshots:
        stamp = snap.get('observed_at')
        node = snap.get('node')
        if not isinstance(node, str) or not node or type(stamp) not in (int, float):
            continue
        if not math.isfinite(stamp) or not 0 <= now-stamp <= max_age or snap.get('fresh') is not True:
            continue
        if node not in latest or stamp > latest[node]['observed_at']:
            latest[node] = snap
    devices = {}
    links = []
    for node, snap in sorted(latest.items()):
        for row in snap.get('devices', []):
            mac = str(row.get('mac', '')).upper()
            if MAC.fullmatch(mac):
                devices.setdefault(mac, []).append({'node': node, 'backend': snap.get('backend'), 'observation': row})
        for link in snap.get('links', []):
            if all(MAC.fullmatch(str(link.get(k, '')).upper()) for k in ('reference', 'remote')):
                links.append({'node': node, 'backend': snap.get('backend'), 'observation': link})
    return {'collectors': sorted(latest), 'devices': [{'mac': mac, 'observations': obs} for mac, obs in sorted(devices.items())], 'links': links}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshots', nargs='+', type=Path)
    parser.add_argument('--max-age', type=float, default=180)
    args = parser.parse_args()
    print(json.dumps(merge_snapshots([json.loads(p.read_text()) for p in args.snapshots], args.max_age), indent=2))


if __name__ == '__main__':
    main()
