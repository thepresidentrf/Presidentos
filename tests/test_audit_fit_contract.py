import importlib.util
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit-fit-contract.py"
SPEC = importlib.util.spec_from_file_location("audit_fit_contract", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FitContractAuditTests(unittest.TestCase):
    def test_incomplete_evidence_stays_blocked(self):
        evidence = {
            "format": MODULE.FORMAT,
            "firmware": {"exact_target_build_verified": False},
            "board": {"part": "Tarkin", "board_id": 3, "sku_id": 4101,
                      "depthcharge_compatible_priority": [
                          "google,tarkin-rev3-sku4101", "google,tarkin-rev3",
                          "google,tarkin-sku4101", "google,tarkin"]},
            "fit": {"default_configuration": None},
            "configurations": [],
            "images": {},
        }
        report = MODULE.audit(evidence)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertFalse(report["bootable"])
        self.assertFalse(report["deployable"])
        self.assertIsNone(report["matched_configuration"])

    def test_metadata_match_never_means_bootable(self):
        evidence = {
            "format": MODULE.FORMAT,
            "firmware": {"exact_target_build_verified": True, "build_or_fit_sha256": "a" * 64},
            "board": {"part": "Tarkin", "board_id": 3, "sku_id": 4101,
                      "depthcharge_compatible_priority": ["google,tarkin-rev3-sku4101"]},
            "fit": {"default_configuration": "conf-tarkin"},
            "configurations": [{"name": "conf-tarkin", "compatible": ["google,tarkin-rev3-sku4101"],
                                "kernel": "kernel-1", "fdt": "fdt-1"}],
            "images": {"kernel-1": {"type": "kernel"}, "fdt-1": {"type": "flat_dt"}},
        }
        report = MODULE.audit(evidence)
        self.assertEqual(report["status"], "METADATA_MATCHED_NOT_BOOTABLE")
        self.assertFalse(report["bootable"])
        self.assertFalse(report["deployable"])

    def test_missing_required_field_is_rejected(self):
        with self.assertRaises(MODULE.EvidenceError):
            MODULE.audit({"format": MODULE.FORMAT})


if __name__ == "__main__":
    unittest.main()
