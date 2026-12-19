import gzip
import io
import json
import tarfile
import tempfile
import unittest
from pathlib import Path
from argparse import Namespace

import importlib.util

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "assemble-phase7.py"
SPEC = importlib.util.spec_from_file_location("assemble_phase7", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
BundleError, assemble, verify = MODULE.BundleError, MODULE.assemble, MODULE.verify


def make_newc(entries):
    out = bytearray()
    ino = 1
    for name, payload in entries + [("TRAILER!!!", b"")]:
        encoded = name.encode() + b"\0"
        fields = [ino, 0o100755, 0, 0, 1, 0, len(payload), 0, 0, 0, 0, len(encoded), 0]
        out.extend(b"070701" + b"".join(f"{value:08x}".encode() for value in fields))
        out.extend(encoded)
        out.extend(b"\0" * ((-len(out)) % 4))
        out.extend(payload)
        out.extend(b"\0" * ((-len(out)) % 4))
        ino += 1
    return gzip.compress(bytes(out))


class Phase7Tests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.phase5 = self.base / "phase5"
        self.phase6 = self.base / "phase6"
        self.phase5.mkdir()
        self.phase6.mkdir()
        (self.phase5 / "kernel").mkdir()
        (self.phase5 / "rootfs").mkdir()
        image = bytearray(128)
        image[0x38:0x3C] = b"ARM\x64"
        (self.phase5 / "kernel/Image").write_bytes(image)
        dtb = bytearray(128)
        import struct
        struct.pack_into(">10I", dtb, 0, 0xD00DFEED, 128, 56, 64, 40, 17, 16, 0, 8, 8)
        (self.phase5 / "kernel/mt8189-skywalker-tarkin.dtb").write_bytes(dtb)
        self._tar_gz(self.phase5 / "kernel/modules-root.tar.gz", {"lib/modules/test.ko": b"module"})
        self._tar_gz(self.phase5 / "rootfs/rootfs-arm64.tar.gz", {"rootfs/etc/presidentos-release": b"PRESIDENTOS"})
        (self.phase6 / "initramfs-arm64.cpio.gz").write_bytes(make_newc([("init", b"#!/bin/sh"), ("bin/busybox", b"busybox")]))
        self.output = self.base / "out"

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def _tar_gz(path, members):
        with tarfile.open(path, "w:gz") as archive:
            for name, payload in members.items():
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))

    def _assemble(self):
        return assemble(Namespace(
            phase5_dir=self.phase5, phase6_dir=self.phase6, output=self.output,
            phase5_run_id="50056037751", phase5_commit="fe1597f000000000000000000000000000000000",
            phase6_run_id="50123574687", phase6_commit="fe1597f000000000000000000000000000000000",
        ))

    def test_assembles_and_verifies_bundle(self):
        bundle = self._assemble()
        verify(bundle)
        manifest = json.loads((bundle / "manifest.json").read_text())
        self.assertFalse(manifest["bootable"])
        self.assertEqual(manifest["sources"]["kernel"]["run_id"], "50056037751")
        self.assertIsNone(manifest["platform"]["root_device"])
        self.assertEqual(manifest["validation"]["tarkin_dtb_header"]["totalsize"], 128)
        self.assertEqual(manifest["validation"]["tarkin_dtb_header"]["version"], 17)
        self.assertTrue((bundle / "SHA256SUMS").is_file())

    def test_rejects_mismatched_phase_source_commits(self):
        bundle = self._assemble()
        manifest_path = bundle / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["sources"]["phase6"]["commit"] = "a" * 40
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaises(BundleError):
            verify(bundle)

    def test_rejects_kernel_provenance_mismatch(self):
        bundle = self._assemble()
        manifest_path = bundle / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        manifest["sources"]["kernel"]["run_id"] = "123456789"
        manifest_path.write_text(json.dumps(manifest))
        with self.assertRaises(BundleError):
            verify(bundle)

    def test_rejects_missing_kernel(self):
        (self.phase5 / "kernel/Image").unlink()
        with self.assertRaises(BundleError):
            self._assemble()

    def test_rejects_wrong_kernel_architecture(self):
        (self.phase5 / "kernel/Image").write_bytes(b"not an arm64 kernel" * 10)
        with self.assertRaises(BundleError):
            self._assemble()

    def test_rejects_initramfs_without_busybox(self):
        (self.phase6 / "initramfs-arm64.cpio.gz").write_bytes(make_newc([("init", b"init")]))
        with self.assertRaises(BundleError):
            self._assemble()

    def test_detects_checksum_tampering(self):
        bundle = self._assemble()
        with (bundle / "kernel/Image").open("ab") as stream:
            stream.write(b"tamper")
        with self.assertRaises(BundleError):
            verify(bundle)

    def test_rejects_invalid_dtb_section_offsets(self):
        dtb = bytearray((self.phase5 / "kernel/mt8189-skywalker-tarkin.dtb").read_bytes())
        import struct
        struct.pack_into(">I", dtb, 8, 4096)
        (self.phase5 / "kernel/mt8189-skywalker-tarkin.dtb").write_bytes(dtb)
        with self.assertRaises(BundleError):
            self._assemble()

    def test_rejects_unsafe_tar_member(self):
        self._tar_gz(self.phase5 / "kernel/modules-root.tar.gz", {"../escape": b"bad"})
        with self.assertRaises(BundleError):
            self._assemble()

    def test_rejects_incomplete_checksum_inventory(self):
        bundle = self._assemble()
        sums = bundle / "SHA256SUMS"
        lines = sums.read_text().splitlines()
        sums.write_text("\n".join(lines[:-1]) + "\n")
        with self.assertRaises(BundleError):
            verify(bundle)

    def test_rejects_cpio_without_trailer(self):
        archive = make_newc([("init", b"#!/bin/sh"), ("bin/busybox", b"busybox")])
        raw = gzip.decompress(archive)
        trailer = raw.rfind(b"TRAILER!!!")
        self.assertGreater(trailer, 0)
        raw = raw[:trailer - 110]
        (self.phase6 / "initramfs-arm64.cpio.gz").write_bytes(gzip.compress(raw))
        with self.assertRaises(BundleError):
            self._assemble()


if __name__ == "__main__":
    unittest.main()
