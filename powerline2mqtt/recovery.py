"""Track collector failure episodes and recovery."""

import time


class Recovery:

    def __init__(self):
        self.failures = 0
        self.consecutive_failures = 0
        self.recoveries = 0
        self.failure_started = None
        self.last_recovery = None
        self.last_recovery_duration = None
        self.last_success = None
        self._failure_monotonic = None

    def record(self, success):
        now = time.time()

        if success:
            self.last_success = now

            if self._failure_monotonic is not None:
                self.recoveries += 1
                self.last_recovery = now
                self.last_recovery_duration = max(
                    0, time.monotonic() - self._failure_monotonic
                )

            self.failure_started = None
            self._failure_monotonic = None
            self.consecutive_failures = 0

        else:
            self.failures += 1
            self.consecutive_failures += 1

            if self.failure_started is None:
                self.failure_started = now
                self._failure_monotonic = time.monotonic()

    def status(self):
        return {
            "failures": self.failures,
            "consecutive_failures": self.consecutive_failures,
            "recoveries": self.recoveries,
            "failure_started": self.failure_started,
            "last_recovery": self.last_recovery,
            "last_recovery_duration": self.last_recovery_duration,
            "last_success": self.last_success,
        }
