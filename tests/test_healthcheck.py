import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts/presidentos-healthcheck.sh"


class HealthcheckTests(unittest.TestCase):
    def test_offline_root_reports_os_and_first_boot_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "etc/presidentos").mkdir(parents=True)
            (root / "etc/presidentos-release").write_text("PRESIDENTOS test\n", encoding="utf-8")
            (root / "etc/presidentos/first-boot-pending").touch()
            env = os.environ.copy()
            env["PRESIDENTOS_SYSROOT"] = str(root)
            result = subprocess.run(
                ["bash", str(SCRIPT)], text=True, capture_output=True, env=env, check=False
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("PRESIDENTOS test", result.stdout)
            self.assertIn("First Config: pending", result.stdout)
            self.assertIn("Diagnostic complete", result.stdout)


if __name__ == "__main__":
    unittest.main()
