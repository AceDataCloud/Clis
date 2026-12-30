"""Each CLI is published separately. Keep configuration output consistent."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class KeyPrivacyTests(unittest.TestCase):
    def test_standalone_previews_offer_the_private_mode(self):
        found = []
        for path in ROOT.glob("*/*_cli/*/*.py"):
            if path.parts[-4] == "sora":
                continue
            text = path.read_text()
            if "settings.api_token[:" in text:
                found.append(path)
                with self.subTest(path=path.relative_to(ROOT)):
                    self.assertIn('os.getenv("ACEDATACLOUD_API_KEY_ONCE"', text)
                    self.assertIn('"Configured" if settings.api_token', text)
        self.assertTrue(found)
