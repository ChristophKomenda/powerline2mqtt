import unittest

from powerline2mqtt.recovery import Recovery


class RecoveryTests(unittest.TestCase):

    def test_failure_episode(self):
        state = Recovery()
        state.record(True)
        state.record(False)
        state.record(False)

        self.assertEqual(state.failures, 2)
        self.assertEqual(state.consecutive_failures, 2)

        state.record(True)

        self.assertEqual(state.recoveries, 1)
        self.assertEqual(state.consecutive_failures, 0)
        self.assertIsNotNone(state.last_recovery_duration)

        state.record(True)

        self.assertEqual(state.recoveries, 1)

    def test_startup_success_is_not_recovery(self):
        state = Recovery()
        state.record(True)

        self.assertEqual(state.recoveries, 0)
