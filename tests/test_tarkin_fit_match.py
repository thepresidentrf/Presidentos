import pathlib
import subprocess
import sys
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT_SCRIPT = REPO_ROOT / "scripts" / "report-tarkin-fit-match.py"


class TarkinFitMatchTests(unittest.TestCase):
    def run_report(self, *args):
        return subprocess.run(
            [sys.executable, str(REPORT_SCRIPT), *args],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_reports_cm1406_board3_sku4101_priority(self):
        result = self.run_report("--board-id", "3", "--sku-id", "4101")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        lines = result.stdout.splitlines()
        self.assertIn("1. google,tarkin-rev3-sku4101", lines)
        self.assertIn("2. google,tarkin-rev3", lines)
        self.assertIn("3. google,tarkin-sku4101", lines)
        self.assertIn("4. google,tarkin", lines)
        self.assertIn("candidates only", result.stdout)

    def test_normalizes_part_like_depthcharge(self):
        result = self.run_report(
            "--part", "TaRk_In", "--board-id", "3", "--sku-id", "4101"
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("1. google,ta-rk-in-rev3-sku4101", result.stdout)
        self.assertIn("4. google,ta-rk-in", result.stdout)

    def test_rejects_invalid_part_characters(self):
        result = self.run_report(
            "--part", "tarkin/rev3", "--board-id", "3", "--sku-id", "4101"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("part must contain only letters", result.stderr)

    def test_rejects_out_of_range_board_id(self):
        result = self.run_report("--board-id", "65536", "--sku-id", "4101")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("board-id must be between 0 and 65535", result.stderr)

    def test_rejects_out_of_range_sku_id(self):
        result = self.run_report("--board-id", "3", "--sku-id", "-1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("sku-id must be between 0 and 65535", result.stderr)


if __name__ == "__main__":
    unittest.main()
