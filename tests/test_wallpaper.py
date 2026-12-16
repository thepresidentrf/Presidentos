#!/usr/bin/env python3
"""Tests for the optional XFCE wallpaper integration."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "system/desktop/apply-wallpaper.sh"


class WallpaperIntegrationTests(unittest.TestCase):
    def make_command(self, directory: Path, output: str = "") -> tuple[Path, Path]:
        log = directory / "xfconf.log"
        command = directory / "xfconf-query"
        command.write_text(
            "#!/usr/bin/env bash\n"
            'if [[ "$*" == *" --list"* ]]; then\n'
            f"  printf '%b' {output!r}\n"
            "else\n"
            f"  printf '%s\n' \"$*\" >> {str(log)!r}\n"
            "fi\n",
            encoding="utf-8",
        )
        command.chmod(0o755)
        return command, log

    def run_script(self, directory: Path, wallpaper: Path) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["PATH"] = f"{directory}:{env.get('PATH', '')}"
        env["PRESIDENTOS_WALLPAPER"] = str(wallpaper)
        return subprocess.run(
            ["bash", str(SCRIPT)],
            text=True,
            capture_output=True,
            env=env,
            check=False,
        )

    def test_missing_wallpaper_is_nonfatal(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            self.make_command(directory)
            result = self.run_script(directory, directory / "missing.jpg")
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_no_backdrop_properties_is_nonfatal(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _, log = self.make_command(directory, "")
            wallpaper = directory / "elysee.jpg"
            wallpaper.write_bytes(b"test")
            result = self.run_script(directory, wallpaper)
            self.assertEqual(result.returncode, 0, result.stderr)
            if log.exists():
                self.assertNotIn("xfce4-desktop", log.read_text(encoding="utf-8"))

    def test_sets_existing_image_and_style_properties(self):
        properties = (
            "/backdrop/screen0/monitor0/workspace0/last-image\n"
            "/backdrop/screen0/monitor0/workspace0/image-style\n"
        )
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            _, log = self.make_command(directory, properties)
            wallpaper = directory / "elysee.jpg"
            wallpaper.write_bytes(b"test")
            result = self.run_script(directory, wallpaper)
            self.assertEqual(result.returncode, 0, result.stderr)
            calls = log.read_text(encoding="utf-8")
            self.assertIn(f"--property /backdrop/screen0/monitor0/workspace0/last-image --set {wallpaper}", calls)
            self.assertIn("--property /backdrop/screen0/monitor0/workspace0/image-style --set 5", calls)


if __name__ == "__main__":
    unittest.main()
