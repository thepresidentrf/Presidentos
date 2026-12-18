import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "assemble-phase5.sh"


class Phase5AssemblyTests(unittest.TestCase):
    def make_inputs(self, base: Path):
        rootfs = base / "rootfs"
        (rootfs / "etc/presidentos").mkdir(parents=True)
        (rootfs / "etc/presidentos-release").write_text("PRESIDENTOS\\n")
        (rootfs / "etc/presidentos/build-info").write_text("ARCHITECTURE=arm64\\n")

        kernel = base / "kernel"
        dtb = kernel / "arch/arm64/boot/dts/mediatek"
        dtb.mkdir(parents=True)
        (kernel / "arch/arm64/boot").mkdir(parents=True, exist_ok=True)
        (kernel / "arch/arm64/boot/Image").write_bytes(b"kernel")
        (dtb / "mt8189-skywalker-tarkin.dtb").write_bytes(b"dtb")
        (kernel / "modules-root.tar.gz").write_bytes(b"modules")
        (kernel / "BUILD-REPORT.txt").write_text("compile only\\n")
        (kernel / "SHA256SUMS").write_text("fixture\\n")

        depth = base / "depthcharge"
        depth.mkdir()
        (depth / "depthcharge-compile-validation.elf").write_bytes(b"elf")
        (depth / "BUILD-STATUS.txt").write_text(
            "COMPILE VALIDATION ONLY — NOT FOR DEPLOYMENT OR DEVICE TESTING.\\n"
            "A real Tarkin static firmware configuration must be generated from the matching board config.\\n"
        )
        (depth / "static_fw_config.generated.h").write_text("placeholder\\n")
        return rootfs, kernel, depth

    def test_creates_compile_only_bundle_and_checksums(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            rootfs, kernel, depth = self.make_inputs(base)
            output = base / "bundle"
            subprocess.run(
                ["bash", str(SCRIPT), str(rootfs), str(kernel), str(depth), str(output)],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertTrue((output / "rootfs/rootfs-arm64.tar.gz").is_file())
            self.assertTrue((output / "kernel/Image").is_file())
            self.assertTrue((output / "kernel/mt8189-skywalker-tarkin.dtb").is_file())
            self.assertTrue((output / "depthcharge/depthcharge-compile-validation.elf").is_file())
            status = (output / "PHASE5-STATUS.txt").read_text()
            self.assertIn("BOOTABLE=NO", status)
            self.assertIn("DEPLOYABLE=NO", status)
            self.assertTrue((output / "SHA256SUMS").is_file())

    def test_refuses_to_overwrite_output(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            rootfs, kernel, depth = self.make_inputs(base)
            output = base / "existing"
            output.mkdir()
            result = subprocess.run(
                ["bash", str(SCRIPT), str(rootfs), str(kernel), str(depth), str(output)],
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("refusing to overwrite", result.stderr)


if __name__ == "__main__":
    unittest.main()
