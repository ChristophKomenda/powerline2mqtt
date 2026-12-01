import json
import re
import unittest
from pathlib import Path

from powerline2mqtt import __version__


class ReleaseVersionTests(unittest.TestCase):

    def test_version_consistency(self):
        manifest = json.loads(
            Path(
                "custom_components/powerline2mqtt/manifest.json"
            ).read_text()
        )

        self.assertEqual(
            manifest["version"], __version__
        )

        haos = Path("haos/config.yaml").read_text()

        match = re.search(
            r'^version:\s*"([^"]+)"',
            haos,
            re.MULTILINE,
        )

        self.assertIsNotNone(match)
        self.assertEqual(match.group(1), __version__)

        self.assertEqual(
            Path("powerline2mqtt/__init__.py").read_bytes(),
            Path("haos/powerline2mqtt/__init__.py").read_bytes(),
        )


if __name__ == "__main__":
    unittest.main()
