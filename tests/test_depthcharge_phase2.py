import tempfile
import unittest
from pathlib import Path
import importlib.util

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare-depthcharge-phase2.py"
spec = importlib.util.spec_from_file_location("prepare_depthcharge_phase2", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class DepthchargeFragmentTests(unittest.TestCase):
    def test_fragment_parser_reads_symbols(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fragment"
            path.write_text('CONFIG_ARCH_ARM=y\nCONFIG_BOARD_DIR="skywalker"\n# comment\n')
            self.assertEqual(module.parse_fragment(path), {
                "CONFIG_ARCH_ARM": "y",
                "CONFIG_BOARD_DIR": '"skywalker"',
            })

    def test_fragment_parser_rejects_conflicting_duplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fragment"
            path.write_text("CONFIG_ARCH_ARM=y\nCONFIG_ARCH_ARM=n\n")
            with self.assertRaises(ValueError):
                module.parse_fragment(path)

    def test_fragment_parser_rejects_unexpected_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fragment"
            path.write_text("not a config line\n")
            with self.assertRaises(ValueError):
                module.parse_fragment(path)

if __name__ == "__main__":
    unittest.main()
