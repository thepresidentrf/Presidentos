import pathlib
import subprocess
import tempfile
import unittest


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
AUDIT_SCRIPT = REPO_ROOT / "scripts" / "audit-kernel-tree.sh"


class KernelAuditTests(unittest.TestCase):
    def make_tree(self, root):
        dts = root / "arch/arm64/boot/dts/mediatek"
        dts.mkdir(parents=True)
        (root / "Makefile").write_text("VERSION = 6\n")
        (root / "arch/arm64").mkdir(exist_ok=True)
        (dts / "mt8189.dtsi").write_text("/ { };\n")
        (dts / "mt6359.dtsi").write_text("/ { };\n")
        (dts / "mt8189-pinfunc.h").write_text("#define PINMUX_TEST 1\n")
        (dts / "mt8189-skywalker.dtsi").write_text(
            '#include "mt8189.dtsi"\n'
            '#include "mt6359.dtsi"\n'
            '#include "mt8189-pinfunc.h"\n'
            "/ { };\n"
        )
        (dts / "mt8189-skywalker-tarkin.dts").write_text(
            '#include "mt8189-skywalker.dtsi"\n'
            '/ { model = "Google Tarkin board"; '
            'compatible = "google,tarkin", "mediatek,mt8189"; };\n'
        )
        (dts / "Makefile").write_text(
            "dtb-$(CONFIG_ARCH_MEDIATEK) += mt8189-skywalker-tarkin.dtb\n"
        )
        return dts

    def run_audit(self, root):
        return subprocess.run(
            ["bash", str(AUDIT_SCRIPT), str(root)],
            text=True,
            capture_output=True,
            check=False,
        )

    def test_accepts_complete_tarkin_source_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_tree(pathlib.Path(tmp))
            result = self.run_audit(pathlib.Path(tmp))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("mt8189-skywalker-tarkin.dtb build target is declared", result.stdout)

    def test_rejects_missing_tarkin_dtb_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            dts = self.make_tree(root)
            (dts / "Makefile").write_text("dtb-y += another-board.dtb\n")
            result = self.run_audit(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Tarkin DTB target is not declared", result.stderr)

    def test_rejects_missing_board_compatible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            dts = self.make_tree(root)
            (dts / "mt8189-skywalker-tarkin.dts").write_text(
                '#include "mt8189-skywalker.dtsi"\n'
                '/ { model = "Google Tarkin board"; };\n'
            )
            result = self.run_audit(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Tarkin board compatible string", result.stderr)

    def test_rejects_missing_pinmux_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            dts = self.make_tree(root)
            (dts / "mt8189-pinfunc.h").unlink()
            result = self.run_audit(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("mt8189-pinfunc.h", result.stderr)

    def test_rejects_broken_skywalker_include_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            dts = self.make_tree(root)
            (dts / "mt8189-skywalker.dtsi").write_text('/include/ "mt8189.dtsi"\n')
            result = self.run_audit(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("does not include the MT8189 SoC description", result.stderr)


if __name__ == "__main__":
    unittest.main()
