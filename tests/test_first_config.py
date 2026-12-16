import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "system/first-config/first_config.py"
SPEC = importlib.util.spec_from_file_location("first_config", SCRIPT)
module = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(module)


class FirstConfigValidationTests(unittest.TestCase):
    def test_valid_usernames(self):
        for value in ("lenny", "user_1", "abc-def", "a"):
            with self.subTest(value=value):
                self.assertTrue(module.valid_username(value))

    def test_invalid_usernames(self):
        for value in ("", "Root", "1user", "two words", "a" * 32):
            with self.subTest(value=value):
                self.assertFalse(module.valid_username(value))

    def test_valid_hostnames(self):
        for value in ("presidentos", "my-device", "A1", "device-2"):
            with self.subTest(value=value):
                self.assertTrue(module.valid_hostname(value))

    def test_invalid_hostnames(self):
        for value in ("", "-device", "device-", "two words", "a" * 64):
            with self.subTest(value=value):
                self.assertFalse(module.valid_hostname(value))


if __name__ == "__main__":
    unittest.main()
