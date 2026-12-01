"""Conservative topology instability hints, not loop detection."""

import time
from collections import deque


class Instability:

    def __init__(self, window=300, threshold=3):
        self.window = window
        self.threshold = threshold
        self.events = deque(maxlen=1024)
        self.previous = None

    def observe(self, signature):
        now = time.monotonic()

        if self.previous is not None and self.previous != signature:
            self.events.append(now)

        self.previous = signature
        self.prune(now)

    def prune(self, now):
        while self.events and now - self.events[0] > self.window:
            self.events.popleft()

    def status(self):
        self.prune(time.monotonic())

        count = len(self.events)

        return {
            "recent_topology_changes": count,
            "window_seconds": self.window,
            "topology_instability": count >= self.threshold,
            "network_loop_confirmed": False,
        }
