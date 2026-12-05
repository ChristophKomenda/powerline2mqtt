"""Local HTTP contract tests for the diagnostics API."""

import json
import socket
import unittest
from urllib.error import HTTPError
from urllib.request import (
    Request,
    ProxyHandler,
    build_opener,
)

from powerline2mqtt.observability import Observability


class DiagnosticsAPITests(unittest.TestCase):

    def setUp(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]

        self.observation = Observability(
            "test",
            "homeplug",
            port=self.port,
        )

        self.addCleanup(self.observation.close)

        self.opener = build_opener(ProxyHandler({}))

        local = "00:11:22:33:44:55"
        remote = "00:11:22:33:44:66"

        self.remote = remote

        self.rows = {
            local: {
                "mac": local,
                "locality": "LOC",
            },
            remote: {
                "mac": remote,
                "locality": "REM",
                "tx": 240,
                "rx": 200,
            },
        }

    def request(self, path, method="GET"):
        return self.opener.open(
            Request(
                f"http://127.0.0.1:{self.port}{path}",
                method=method,
            ),
            timeout=5,
        )

    def get_json(self, path="/api/v1/diagnostics"):
        with self.request(path) as response:
            self.assertEqual(response.status, 200)
            return json.loads(response.read())

    def train(self):
        for _ in range(11):
            self.observation.observe(self.rows)

    def test_unknown_before_first_observation(self):
        result = self.get_json()

        self.assertFalse(result["fresh"])
        self.assertEqual(result["status"], "unknown")

    def test_schema_version(self):
        self.assertEqual(
            self.get_json()["schema_version"], 1
        )

    def test_json_content_type(self):
        with self.request("/api/v1/diagnostics") as response:
            self.assertEqual(
                response.headers.get_content_type(),
                "application/json",
            )

    def test_no_cache(self):
        with self.request("/api/v1/diagnostics") as response:
            self.assertEqual(
                response.headers["Cache-Control"],
                "no-store",
            )

    def test_content_length(self):
        with self.request("/api/v1/diagnostics") as response:
            body = response.read()

            self.assertEqual(
                int(response.headers["Content-Length"]),
                len(body),
            )

    def test_healthy_report(self):
        self.train()

        result = self.get_json()

        self.assertTrue(result["fresh"])
        self.assertEqual(result["status"], "healthy")
        self.assertEqual(result["node"], "test")

    def test_degraded_report(self):
        self.train()

        self.rows[self.remote]["tx"] = 60

        for _ in range(3):
            self.observation.observe(self.rows)

        result = self.get_json()

        self.assertEqual(result["status"], "degraded")
        self.assertFalse(result["root_cause_confirmed"])
        self.assertTrue(result["recommendations"])

    def test_invalidated_observation(self):
        self.train()
        self.observation.invalidate_observation()

        result = self.get_json()

        self.assertFalse(result["fresh"])
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["adapters"], [])

    def test_topology_consistency(self):
        self.train()

        diagnostics = self.get_json()
        topology = self.get_json("/api/v1/topology")

        self.assertEqual(
            diagnostics,
            topology["diagnostics"],
        )

    def test_metrics_compatibility(self):
        self.train()

        with self.request("/metrics") as response:
            self.assertEqual(response.status, 200)

            self.assertEqual(
                response.headers.get_content_type(),
                "text/plain",
            )

            self.assertTrue(response.read())

    def test_unknown_endpoint_rejected(self):
        with self.assertRaises(HTTPError) as error:
            self.request("/api/v1/nonexistent")

        self.assertEqual(error.exception.code, 404)
        error.exception.close()

    def test_write_method_rejected(self):
        self.train()

        before = self.get_json()

        with self.assertRaises(HTTPError) as error:
            self.request(
                "/api/v1/diagnostics",
                method="POST",
            )

        self.assertIn(error.exception.code, (405, 501))
        error.exception.close()

        self.assertEqual(before, self.get_json())

    def test_repeated_reads_do_not_train_baseline(self):
        self.observation.observe(self.rows)

        before = self.get_json()

        for _ in range(20):
            self.assertEqual(self.get_json(), before)

        self.assertEqual(before["status"], "learning")

    def test_strict_json(self):
        self.train()

        def invalid_constant(value):
            raise ValueError(value)

        with self.request("/api/v1/diagnostics") as response:
            result = json.loads(
                response.read(),
                parse_constant=invalid_constant,
            )

        self.assertEqual(result["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
