"""Conservative topology instability hints, not loop detection."""

import time
from collections import OrderedDict, deque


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



class AdapterFlapping:
    """Track repeated observed adapter disappearance and recovery."""

    def __init__(
        self,
        window=900,
        threshold=3,
        missing_samples=2,
        max_adapters=256,
        max_gap=180,
        clock=time.monotonic,
    ):
        if min(
            window, threshold, missing_samples,
            max_adapters, max_gap
        ) <= 0:
            raise ValueError("Invalid flapping configuration")

        self.window = window
        self.threshold = threshold
        self.missing_samples = missing_samples
        self.max_adapters = max_adapters
        self.max_gap = max_gap
        self.clock = clock

        self.reference = None
        self.last_observation = None
        self.adapters = OrderedDict()

    def invalidate(self):
        """Break continuity after failed or ambiguous observations."""
        self.adapters.clear()
        self.reference = None
        self.last_observation = None

    def observe(self, reference, remotes):
        now = self.clock()

        if not reference:
            self.invalidate()
            return self.status()

        if (
            reference != self.reference
            or self.last_observation is None
            or now < self.last_observation
            or now - self.last_observation > self.max_gap
        ):
            self.invalidate()

        self.reference = reference
        self.last_observation = now

        remotes = set(remotes)

        for mac in list(self.adapters):
            state = self.adapters[mac]

            if mac in remotes:
                if state["missing_confirmed"]:
                    state["interruptions"].append(now)

                state["missing"] = 0
                state["missing_confirmed"] = False
                state["last_seen"] = now

                self.adapters.move_to_end(mac)
            else:
                state["missing"] = min(
                    state["missing"] + 1,
                    self.missing_samples,
                )

                if state["missing"] >= self.missing_samples:
                    state["missing_confirmed"] = True

            events = state["interruptions"]

            while events and now - events[0] > self.window:
                events.popleft()

            if (
                mac not in remotes
                and now - state["last_seen"] > self.window
            ):
                self.adapters.pop(mac, None)

        for mac in sorted(remotes):
            if mac not in self.adapters:
                self.adapters[mac] = {
                    "missing": 0,
                    "missing_confirmed": False,
                    "last_seen": now,
                    "interruptions": deque(maxlen=1024),
                }

        while len(self.adapters) > self.max_adapters:
            self.adapters.popitem(last=False)

        return self.status()

    def status(self):
        now = self.clock()

        if (
            self.last_observation is None
            or now < self.last_observation
            or now - self.last_observation > self.max_gap
        ):
            return {
                "status": "unknown",
                "window_seconds": self.window,
                "reference": None,
                "adapters": [],
            }

        result = []

        for mac, state in self.adapters.items():
            count = sum(
                0 <= now - event <= self.window
                for event in state["interruptions"]
            )

            if state["missing_confirmed"]:
                status = "missing"
            elif state["missing"]:
                status = "suspected_missing"
            elif count >= self.threshold:
                status = "flapping"
            else:
                status = "observed"

            result.append({
                "mac": mac,
                "status": status,
                "completed_interruptions": count,
                "consecutive_missing_samples": state["missing"],
                "flapping_detected": count >= self.threshold,
            })

        return {
            "status": "observed",
            "window_seconds": self.window,
            "reference": self.reference,
            "adapters": result,
        }
