#!/usr/bin/env python3
"""Assemble and validate a host-side PRESIDENTOS Phase 7 bundle.

This tool never creates a flashable image and never writes to a device.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import shutil
import struct
import tarfile
import tempfile
from pathlib import Path

REQUIRED = (
    "kernel/Image",
    "kernel/mt8189-skywalker-tarkin.dtb",
    "kernel/modules-root.tar.gz",
    "initramfs/initramfs-arm64.cpio.gz",
    "rootfs/rootfs-arm64.tar.gz",
)
STATUS = """PRESIDENTOS PHASE 7 — HOST-SIDE INTEGRATION BUNDLE
STATUS=ASSEMBLED_AND_VALIDATED
ARCHITECTURE=ARM64
BOARD=Google Tarkin / MediaTek MT8189 (target; hardware compatibility unverified)
BOOTABLE=NO
DEPLOYABLE=NO
FLASHABLE=NO
HARDWARE_TESTED=NO
ROOT_DEVICE=UNRESOLVED
FIRMWARE_MODIFIED=NO
CHROMEBOOK_STORAGE_WRITTEN=NO

This is a reproducible host-side collection of separately built artifacts.
It is not a boot image, installer, firmware package, or hardware-tested system.
Do not flash or install it on a Chromebook.
"""


class BundleError(Exception):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def require_file(path: Path) -> None:
    if not path.is_file() or path.stat().st_size == 0:
        raise BundleError(f"required file is missing or empty: {path}")


def check_tar_gz(path: Path, required_member: str | None = None) -> None:
    try:
        with tarfile.open(path, "r:gz") as archive:
            members = archive.getmembers()
            if not members:
                raise BundleError(f"empty tar archive: {path}")
            names = {m.name.lstrip("./") for m in members}
            if required_member and required_member not in names:
                raise BundleError(f"{path} does not contain {required_member}")
    except (tarfile.TarError, OSError) as exc:
        raise BundleError(f"invalid gzip tar archive {path}: {exc}") from exc


def check_newc_gzip(path: Path) -> dict[str, bool]:
    """Parse cpio newc headers and confirm /init and /bin/busybox exist."""
    found: set[str] = set()
    try:
        with gzip.open(path, "rb") as stream:
            data = stream.read()
    except (OSError, EOFError) as exc:
        raise BundleError(f"invalid gzip initramfs: {exc}") from exc
    offset = 0
    while offset + 110 <= len(data):
        header = data[offset:offset + 110]
        magic = header[:6]
        if magic not in (b"070701", b"070702"):
            raise BundleError("initramfs is not a cpio newc archive")
        try:
            fields = [int(header[i:i + 8], 16) for i in range(6, 110, 8)]
            filesize, namesize = fields[6], fields[11]
        except ValueError as exc:
            raise BundleError("malformed cpio newc header") from exc
        offset += 110
        if namesize < 1 or offset + namesize > len(data):
            raise BundleError("invalid cpio filename length")
        raw_name = data[offset:offset + namesize]
        name = raw_name[:-1].decode("utf-8", "strict").lstrip("./")
        offset = (offset + namesize + 3) & ~3
        if name == "TRAILER!!!":
            break
        if offset + filesize > len(data):
            raise BundleError("truncated cpio file data")
        found.add(name)
        offset = (offset + filesize + 3) & ~3
    else:
        raise BundleError("cpio trailer is missing")
    has_init = "init" in found
    has_busybox = "bin/busybox" in found
    if not has_init or not has_busybox:
        raise BundleError("initramfs must contain init and bin/busybox")
    return {"init": has_init, "busybox": has_busybox}


def assemble(args: argparse.Namespace) -> Path:
    phase5 = args.phase5_dir.resolve()
    phase6 = args.phase6_dir.resolve()
    output = args.output.resolve()
    if not phase5.is_dir() or not phase6.is_dir():
        raise BundleError("Phase 5 and Phase 6 input directories must exist")
    if output.exists():
        raise BundleError(f"refusing to overwrite existing output: {output}")

    sources = {
        "kernel/Image": phase5 / "kernel/Image",
        "kernel/mt8189-skywalker-tarkin.dtb": phase5 / "kernel/mt8189-skywalker-tarkin.dtb",
        "kernel/modules-root.tar.gz": phase5 / "kernel/modules-root.tar.gz",
        "rootfs/rootfs-arm64.tar.gz": phase5 / "rootfs/rootfs-arm64.tar.gz",
        "initramfs/initramfs-arm64.cpio.gz": phase6 / "initramfs-arm64.cpio.gz",
    }
    for source in sources.values():
        require_file(source)

    image = sources["kernel/Image"].read_bytes()
    if len(image) < 64 or image[0x38:0x3C] != b"ARM\x64":
        raise BundleError("kernel Image does not have the AArch64 Linux Image magic")
    dtb = sources["kernel/mt8189-skywalker-tarkin.dtb"].read_bytes()
    if len(dtb) < 40 or dtb[:4] != bytes.fromhex("d00dfeed"):
        raise BundleError("DTB does not have the flattened device-tree magic")

    check_tar_gz(sources["kernel/modules-root.tar.gz"])
    check_tar_gz(sources["rootfs/rootfs-arm64.tar.gz"], "etc/presidentos-release")
    initramfs_contents = check_newc_gzip(sources["initramfs/initramfs-arm64.cpio.gz"])

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".phase7-", dir=output.parent) as temp:
        stage = Path(temp) / "bundle"
        for relative, source in sources.items():
            destination = stage / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)

        files = []
        for relative in REQUIRED:
            path = stage / relative
            files.append({
                "path": relative,
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            })
        manifest = {
            "format": "presidentos-phase7-bundle-v1",
            "architecture": "aarch64",
            "target": {"board": "Google Tarkin", "soc": "MediaTek MT8189",
                       "hardware_compatibility": "unverified"},
            "sources": {
                "phase5": {"run_id": args.phase5_run_id, "commit": args.phase5_commit},
                "phase6": {"run_id": args.phase6_run_id, "commit": args.phase6_commit},
            },
            "validation": {
                "kernel_aarch64_image_magic": True,
                "tarkin_dtb_fdt_magic": True,
                "modules_tar_gz": True,
                "rootfs_tar_gz_with_presidentos_marker": True,
                "initramfs_cpio_newc_gzip": True,
                "initramfs_contents": initramfs_contents,
            },
            "platform": {
                "root_device": None,
                "kernel_command_line": None,
                "fit_metadata": None,
                "depthcharge_configuration": None,
                "verified_boot_contract": "unverified",
            },
            "bootable": False,
            "deployable": False,
            "files": files,
        }
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        (stage / "PHASE7-STATUS.txt").write_text(STATUS)
        checksum_paths = sorted(p for p in stage.rglob("*") if p.is_file())
        with (stage / "SHA256SUMS").open("w") as sums:
            for path in checksum_paths:
                rel = path.relative_to(stage).as_posix()
                sums.write(f"{sha256(path)}  {rel}\n")
        shutil.move(str(stage), output)
    return output


def verify(bundle: Path) -> None:
    for relative in REQUIRED:
        require_file(bundle / relative)
    manifest_path = bundle / "manifest.json"
    status_path = bundle / "PHASE7-STATUS.txt"
    sums_path = bundle / "SHA256SUMS"
    for path in (manifest_path, status_path, sums_path):
        require_file(path)
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("format") != "presidentos-phase7-bundle-v1":
        raise BundleError("unsupported manifest format")
    if manifest.get("architecture") != "aarch64" or manifest.get("bootable") is not False:
        raise BundleError("manifest architecture/bootability fields are invalid")
    listed = {item["path"]: item for item in manifest.get("files", [])}
    for relative in REQUIRED:
        path = bundle / relative
        item = listed.get(relative)
        if not item or item.get("sha256") != sha256(path) or item.get("size_bytes") != path.stat().st_size:
            raise BundleError(f"manifest mismatch for {relative}")
    for line in sums_path.read_text().splitlines():
        digest, relative = line.split("  ", 1)
        path = bundle / relative
        require_file(path)
        if sha256(path) != digest:
            raise BundleError(f"SHA256SUMS mismatch for {relative}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("assemble")
    build.add_argument("--phase5-dir", type=Path, required=True)
    build.add_argument("--phase6-dir", type=Path, required=True)
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--phase5-run-id", required=True)
    build.add_argument("--phase5-commit", required=True)
    build.add_argument("--phase6-run-id", required=True)
    build.add_argument("--phase6-commit", required=True)
    check = sub.add_parser("verify")
    check.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "assemble":
            result = assemble(args)
            verify(result)
            print(f"Phase 7 bundle assembled and verified: {result}")
        else:
            verify(args.bundle.resolve())
            print(f"Phase 7 bundle verified: {args.bundle}")
    except (BundleError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        parser.exit(1, f"PHASE 7 ERROR: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
