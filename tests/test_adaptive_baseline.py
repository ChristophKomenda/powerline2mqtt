"""Adaptive baseline and compatibility tests."""

import unittest

from powerline2mqtt.baseline import (
    AdaptiveBaseline,
    LinkBaselines,
)
from powerline2mqtt.observability import Observability


class AdaptiveBaselineTests(unittest.TestCase):

    def trained(self):
        state = AdaptiveBaseline()
        for _ in range(10):
            state.assess(240)
        return state

    def test_learning(self):
        state = AdaptiveBaseline()
        for _ in range(10):
            self.assertEqual(
                state.assess(240)["status"], "learning"
            )

    def test_healthy(self):
        state = self.trained()
        self.assertEqual(
            state.assess(230)["status"], "healthy"
        )

    def test_confirmed_degradation(self):
        state = self.trained()

        for _ in range(2):
            self.assertEqual(
                state.assess(80)["status"],
                "suspected_degradation",
            )

        self.assertEqual(
            state.assess(80)["status"], "degraded"
        )

    def test_baseline_does_not_learn_degradation(self):
        state = self.trained()

        for _ in range(100):
            result = state.assess(60)

        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["baseline_mbps"], 240)

    def test_recovery(self):
        state = self.trained()

        for _ in range(5):
            state.assess(60)

        result = state.assess(240)

        self.assertEqual(result["status"], "healthy")
        self.assertEqual(
            result["consecutive_bad_samples"], 0
        )

    def test_unknown_values(self):
        state = self.trained()

        for value in (
            None, 0, -1, True, "100",
            float("nan"), float("inf"), 10 ** 400,
        ):
            self.assertEqual(
                state.assess(value)["status"], "unknown"
            )

    def test_unknown_interrupts_confirmation(self):
        state = self.trained()
        state.assess(60)
        state.assess(60)
        state.assess(None)

        self.assertEqual(
            state.assess(60)["status"],
            "suspected_degradation",
        )

    def test_reference_isolation(self):
        states = LinkBaselines()

        for _ in range(10):
            states.assess("ref-a", "remote", "tx", 240)

        result = states.assess(
            "ref-b", "remote", "tx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_direction_isolation(self):
        states = LinkBaselines()

        for _ in range(10):
            states.assess("ref", "remote", "tx", 240)

        result = states.assess(
            "ref", "remote", "rx", 60
        )

        self.assertEqual(result["status"], "learning")

    def test_bounded_memory(self):
        states = LinkBaselines(max_links=5)

        for index in range(100):
            states.assess(
                "ref", str(index), "tx", 240
            )

        self.assertEqual(len(states.states), 5)

    def test_missing_link_interrupts_confirmation(self):
        states = LinkBaselines()
        key = ("ref", "remote", "tx")

        for _ in range(10):
            states.assess(*key, 240)

        states.assess(*key, 60)
        states.assess(*key, 60)
        states.retain(set())

        self.assertEqual(
            states.assess(*key, 60)["status"],
            "suspected_degradation",
        )

    def test_observability_integration(self):
        observation = Observability("test", "homeplug")
        local = "00:11:22:33:44:55"
        remote = "00:11:22:33:44:66"

        def rows(tx):
            return {
                local: {
                    "mac": local,
                    "locality": "LOC",
                },
                remote: {
                    "mac": remote,
                    "locality": "REM",
                    "tx": tx,
                    "rx": 200,
                },
            }

        try:
            for _ in range(10):
                observation.observe(rows(240))

            for _ in range(3):
                observation.observe(rows(60))

            link = observation.current()["links"][0]

            self.assertEqual(
                link["quality"]["tx"]["status"],
                "degraded",
            )

            self.assertEqual(
                link["quality"]["rx"]["status"],
                "healthy",
            )

            self.assertEqual(link["tx"], 60)
            self.assertIn("degraded", link)
            self.assertIn("direction_verified", link)
        finally:
            observation.close()


if __name__ == "__main__":
    unittest.main()
