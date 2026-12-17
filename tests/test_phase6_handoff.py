import gzip
import importlib.util
import json
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "phase6_handoff.py"
SPEC = importlib.util.spec_from_file_location("phase6_handoff", MODULE_PATH)
phase6 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(phase6)


class Phase6HandoffTests(unittest.TestCase):
    def make_bundle(self, base: Path) -> Path:
        bundle = base / "bundle"
        (bundle / "kernel").mkdir(parents=True)
        (bundle / "rootfs").mkdir()
        (bundle / "initramfs").mkdir()
        (bundle / "kernel/Image").write_bytes(b"kernel-image-fixture")
        (bundle / "kernel/mt8189-skywalker-tarkin.dtb").write_bytes(b"dtb-fixture")
        with gzip.open(bundle / "initramfs/initramfs-arm64.cpio.gz", "wb") as stream:
            stream.write(b"070701" + b"fixture-cpio-payload")
        rootfs = bundle / "rootfs/rootfs-arm64.tar.gz"
        with tarfile.open(rootfs, "w:gz") as archive:
            for name, payload in (
                ("etc/presidentos-release", b"PRESIDENTOS\n"),
                ("etc/presidentos/build-info", b"ARCHITECTURE=arm64\n"),
            ):
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                import io
                archive.addfile(info, io.BytesIO(payload))
        return bundle

    def write_manifest(self, bundle: Path, base: Path) -> Path:
        manifest = phase6.build_manifest(
            bundle, "verified-platform-metadata", "fixture-rootfs-id", True
        )
        path = base / "handoff-manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        return path

    def test_valid_bundle_passes(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            manifest = self.write_manifest(bundle, base)
            phase6.validate_manifest(bundle, manifest)

    def test_missing_artifact_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            (bundle / "kernel/Image").unlink()
            with self.assertRaises(phase6.HandoffError):
                phase6.build_manifest(bundle, "source", "id", True)

    def test_checksum_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            manifest = self.write_manifest(bundle, base)
            (bundle / "kernel/Image").write_bytes(b"kernel-image-altered")
            with self.assertRaisesRegex(phase6.HandoffError, "SHA-256 mismatch"):
                phase6.validate_manifest(bundle, manifest)

    def test_wrong_architecture_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            manifest = self.write_manifest(bundle, base)
            data = json.loads(manifest.read_text())
            data["architecture"] = "x86_64"
            manifest.write_text(json.dumps(data))
            with self.assertRaisesRegex(phase6.HandoffError, "architecture"):
                phase6.validate_manifest(bundle, manifest)

    def test_rootfs_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            rootfs = bundle / "rootfs/rootfs-arm64.tar.gz"
            with tarfile.open(rootfs, "w:gz") as archive:
                import io
                payload = b"malicious"
                info = tarfile.TarInfo("../../etc/presidentos-release")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
            with self.assertRaisesRegex(phase6.HandoffError, "unsafe path"):
                phase6.inspect_rootfs(rootfs)

    def test_unverified_root_device_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            with self.assertRaisesRegex(phase6.HandoffError, "not verified"):
                phase6.build_manifest(bundle, "unknown", "unknown", False)

    def test_missing_root_device_metadata_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            bundle = self.make_bundle(base)
            manifest = self.write_manifest(bundle, base)
            data = json.loads(manifest.read_text())
            data["root_device"] = {"verified": False}
            manifest.write_text(json.dumps(data))
            with self.assertRaisesRegex(phase6.HandoffError, "missing or unverified"):
                phase6.validate_manifest(bundle, manifest)


if __name__ == "__main__":
    unittest.main()
