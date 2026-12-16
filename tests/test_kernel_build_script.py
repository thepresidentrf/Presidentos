import pathlib
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "build-kernel-tarkin-dtb.sh"


class KernelBuildScriptTests(unittest.TestCase):
    def run_script(self, *args, env=None):
        return subprocess.run(
            ["bash", str(SCRIPT), *map(str, args)],
            text=True,
            capture_output=True,
            check=False,
            env=env,
        )

    def test_requires_source_and_output_arguments(self):
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("usage:", result.stderr)

    def test_refuses_nonempty_output_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            source = root / "linux"
            output = root / "out"
            source.mkdir()
            output.mkdir()
            marker = output / "keep.txt"
            marker.write_text("do not overwrite")
            result = self.run_script(source, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must be empty", result.stderr)
            self.assertEqual(marker.read_text(), "do not overwrite")

    def test_refuses_output_inside_kernel_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp) / "linux"
            source.mkdir()
            output = source / "build"
            result = self.run_script(source, output)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("outside the kernel source tree", result.stderr)


if __name__ == "__main__":
    unittest.main()
