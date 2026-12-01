import unittest
from unittest.mock import patch

from powerline2mqtt.live import Aggregator, error_code
from test_live import sample


class AggregatorDiagnosticsTests(unittest.TestCase):

    def test_known_error(self):
        self.assertEqual(
            error_code(ValueError("Invalid timestamp")),
            "invalid_timestamp",
        )

    def test_untrusted_error_not_exposed(self):
        self.assertEqual(
            error_code(ValueError("private secret")),
            "validation_error",
        )

    @patch("powerline2mqtt.live.fetch")
    def test_recovery_clears_error(self, fetch):
        aggregator = Aggregator({"a": "local"})

        fetch.side_effect = ValueError("Invalid timestamp")
        aggregator.poll()

        status = aggregator.current()["collector_status"]["a"]

        self.assertEqual(
            status["error_code"], "invalid_timestamp"
        )

        fetch.side_effect = None
        fetch.return_value = sample("a")

        aggregator.poll()

        status = aggregator.current()["collector_status"]["a"]

        self.assertTrue(status["fresh"])
        self.assertIsNone(status["error_code"])
