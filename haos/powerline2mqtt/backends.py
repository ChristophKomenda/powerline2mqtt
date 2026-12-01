"""Explicit backend registry; no automatic probing or fallback."""
import subprocess
from .parser import parse_topology
from .fritzbox import FritzBoxClient


class HomePlugBackend:
    def __init__(self, env):
        self.interface = env.get('PLC_INTERFACE', 'eth0')

    def poll(self):
        result = subprocess.run(['plcstat', '-i', self.interface, '-t'],
                                capture_output=True, text=True, timeout=20, check=True)
        return parse_topology(result.stdout)


class FritzBoxBackend:
    def __init__(self, env):
        self.interface = 'fritzbox'
        self.reference = env['FRITZBOX_REFERENCE_MAC']
        self.allow_failover = env.get(
            'FRITZBOX_REFERENCE_FAILOVER', 'false'
        ).lower() == 'true'
        self.effective_reference = None
        self.reference_changes = 0
        self.client = FritzBoxClient(env['FRITZBOX_URL'], env['FRITZBOX_USERNAME'], env['FRITZBOX_PASSWORD'])

    def poll(self):
        if self.allow_failover:
            rows = self.client.poll(self.reference, allow_failover=True)
        else:
            rows = self.client.poll(self.reference)
            selected = self.reference.upper()
        if self.allow_failover:
            selected = next((mac for mac, row in rows.items()
                             if row.get('locality') == 'LOC'), None)
            if selected is None:
                raise ValueError('No effective reference adapter')
        if self.effective_reference not in (None, selected):
            self.reference_changes += 1
        self.effective_reference = selected
        return rows


BACKENDS = {'homeplug': HomePlugBackend, 'fritzbox': FritzBoxBackend}


def create_backend(name, env):
    if name not in BACKENDS:
        raise ValueError('Unsupported POWERLINE_BACKEND')
    return BACKENDS[name](env)
