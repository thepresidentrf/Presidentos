import pathlib
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "integrate-kernel-patches.sh"


class KernelPatchIntegrationTests(unittest.TestCase):
    def run_script(self, *args):
        return subprocess.run(
            ["bash", str(SCRIPT), *map(str, args)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_requires_source_and_patch_directory(self):
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage:", result.stderr)

    def test_rejects_non_git_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            source = root / "linux"
            source.mkdir()
            result = self.run_script(source, root / "patches")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Git checkout", result.stderr)

    def test_refuses_nonempty_patch_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            source = root / "linux"
            source.mkdir()
            subprocess.run(["git", "init", str(source)], check=True, capture_output=True)
            patches = root / "patches"
            patches.mkdir()
            marker = patches / "keep.txt"
            marker.write_text("do not overwrite")
            result = self.run_script(source, patches)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must be empty", result.stderr)
            self.assertEqual(marker.read_text(), "do not overwrite")


if __name__ == "__main__":
    unittest.main()
