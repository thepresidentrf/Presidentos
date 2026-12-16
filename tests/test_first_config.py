import importlib.util
import tempfile
import unittest
from unittest.mock import patch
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

    def test_password_policy(self):
        for value in ("long-enough-password", "0123456789"):
            with self.subTest(value=value):
                self.assertTrue(module.valid_password(value))
        for value in ("short", "012345678\\nother:password", "0123456789\\r", "0123456789\\0"):
            with self.subTest(value=repr(value)):
                self.assertFalse(module.valid_password(value))


    def test_configure_hostname_updates_local_hosts_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            hosts_file = Path(temporary) / "hosts"
            hosts_file.write_text(
                "127.0.0.1 localhost\n127.0.1.1 presidentos\n::1 localhost ip6-localhost\n",
                encoding="utf-8",
            )
            with patch.object(module, "HOSTS_FILE", hosts_file), patch.object(module, "run") as run:
                module.configure_hostname("my-device")
            run.assert_called_once_with(["hostnamectl", "set-hostname", "my-device"])
            self.assertEqual(
                hosts_file.read_text(encoding="utf-8"),
                "127.0.0.1 localhost\n127.0.1.1\tmy-device\n::1 localhost ip6-localhost\n",
            )

    def test_configure_hostname_adds_missing_hosts_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            hosts_file = Path(temporary) / "hosts"
            hosts_file.write_text("127.0.0.1 localhost\n", encoding="utf-8")
            with patch.object(module, "HOSTS_FILE", hosts_file), patch.object(module, "run"):
                module.configure_hostname("president-laptop")
            self.assertIn("127.0.1.1\tpresident-laptop\n", hosts_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
