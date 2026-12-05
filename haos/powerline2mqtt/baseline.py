"""Bounded, reference-aware link quality assessment."""

from collections import OrderedDict, deque
from statistics import median
import math


class AdaptiveBaseline:
    """Track a rolling healthy reference for one measurement."""

    def __init__(self):
        self.samples = deque(maxlen=60)
        self.bad_samples = 0

    def assess(self, value):
        try:
            valid = (
                type(value) in (int, float)
                and math.isfinite(value)
                and value > 0
            )
        except (OverflowError, ValueError):
            valid = False

        baseline = (
            float(median(self.samples))
            if len(self.samples) >= 10
            else None
        )

        def result(status, ratio=None):
            return {
                "status": status,
                "baseline_mbps": baseline,
                "ratio": ratio,
                "learning_samples": len(self.samples),
                "consecutive_bad_samples": self.bad_samples,
            }

        if not valid:
            self.bad_samples = 0
            return result("unknown")

        value = float(value)

        if baseline is None:
            self.samples.append(value)
            return result("learning")

        ratio = value / baseline

        if ratio < 0.60:
            self.bad_samples += 1
            return result(
                "degraded" if self.bad_samples >= 3
                else "suspected_degradation",
                ratio,
            )

        self.bad_samples = 0

        # Do not train on borderline measurements.
        if ratio >= 0.80:
            self.samples.append(value)

        return result("healthy", ratio)


class LinkBaselines:
    """Keep independent, bounded state for each observed link."""

    def __init__(self, max_links=512):
        if max_links < 1:
            raise ValueError("Invalid baseline capacity")

        self.max_links = max_links
        self.states = OrderedDict()

    def assess(self, reference, remote, direction, value):
        key = (reference, remote, direction)

        if key not in self.states:
            self.states[key] = AdaptiveBaseline()

        self.states.move_to_end(key)

        while len(self.states) > self.max_links:
            self.states.popitem(last=False)

        return self.states[key].assess(value)

    def retain(self, active_keys, reset=False):
        for key, state in self.states.items():
            if reset or key not in active_keys:
                state.bad_samples = 0
