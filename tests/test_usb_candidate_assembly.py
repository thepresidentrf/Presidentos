import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
class UsbCandidateAssemblyTests(unittest.TestCase):
    def test_candidate_marks_boot_chain_unverified(self):
        s=(ROOT/"scripts/assemble-usb-candidate.py").read_text()
        self.assertIn('"bootable":False',s)
        self.assertIn('"fit_metadata":None',s)
        self.assertIn('"usb_boot_acceptance":"unverified"',s)
        self.assertIn('scripts/assemble-phase7.py',s)
    def test_candidate_checks_all_artifact_inputs(self):
        s=(ROOT/"scripts/assemble-usb-candidate.py").read_text()
        for name in ("Image","mt8189-skywalker-tarkin.dtb","modules-root.tar.gz",
                     "initramfs-arm64.cpio.gz","presidentos-rootfs-arm64-xfce.ext4"):
            self.assertIn(name,s)
if __name__=="__main__": unittest.main()
