import importlib.util
import tempfile
import unittest
from unittest.mock import call, patch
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

    def test_create_user_reprompts_for_invalid_password(self):
        with patch("builtins.input", return_value="testuser"), patch.object(
            module.getpass, "getpass",
            side_effect=["short", "short", "long-password", "long-password"],
        ), patch.object(module.subprocess, "run") as subprocess_run, patch.object(
            module, "run"
        ) as command_run:
            module.create_user()

        self.assertEqual(subprocess_run.call_count, 4)
        self.assertEqual(command_run.call_args_list[0], call([
            "useradd", "--create-home", "--shell", "/bin/bash",
            "--groups", "sudo,audio,video,plugdev", "testuser",
        ]))
        self.assertEqual(
            command_run.call_args_list[1],
            call(["chpasswd"], input_text="testuser:long-password\\n"),
        )

    def test_failed_password_application_rolls_back_new_account(self):
        def fail_chpasswd(args, *, input_text=None):
            if args == ["chpasswd"]:
                raise module.subprocess.CalledProcessError(1, args)

        with patch("builtins.input", return_value="testuser"), patch.object(
            module.getpass, "getpass", side_effect=["long-password", "long-password"]
        ), patch.object(module.subprocess, "run") as subprocess_run, patch.object(
            module, "run", side_effect=fail_chpasswd
        ):
            with self.assertRaises(module.subprocess.CalledProcessError):
                module.create_user()

        subprocess_run.assert_any_call(["userdel", "--remove", "testuser"], check=False)

    def test_configure_hostname_updates_local_hosts_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            hosts_file = Path(temporary) / "hosts"
            hosts_file.write_text(
                "127.0.0.1 localhost\\n127.0.1.1 presidentos\\n::1 localhost ip6-localhost\\n",
                encoding="utf-8",
            )
            with patch.object(module, "HOSTS_FILE", hosts_file), patch.object(module, "run") as run:
                module.configure_hostname("my-device")
            run.assert_called_once_with(["hostnamectl", "set-hostname", "my-device"])
            self.assertEqual(
                hosts_file.read_text(encoding="utf-8"),
                "127.0.0.1 localhost\\n127.0.1.1\\tmy-device\\n::1 localhost ip6-localhost\\n",
            )

    def test_configure_hostname_adds_missing_hosts_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            hosts_file = Path(temporary) / "hosts"
            hosts_file.write_text("127.0.0.1 localhost\\n", encoding="utf-8")
            with patch.object(module, "HOSTS_FILE", hosts_file), patch.object(module, "run"):
                module.configure_hostname("president-laptop")
            self.assertIn("127.0.1.1\\tpresident-laptop\\n", hosts_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
