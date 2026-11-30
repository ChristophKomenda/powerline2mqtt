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
        self.client = FritzBoxClient(env['FRITZBOX_URL'], env['FRITZBOX_USERNAME'], env['FRITZBOX_PASSWORD'])

    def poll(self):
        return self.client.poll(self.reference)


BACKENDS = {'homeplug': HomePlugBackend, 'fritzbox': FritzBoxBackend}


def create_backend(name, env):
    if name not in BACKENDS:
        raise ValueError('Unsupported POWERLINE_BACKEND')
    return BACKENDS[name](env)
