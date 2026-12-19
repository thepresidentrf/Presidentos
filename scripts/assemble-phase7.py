#!/usr/bin/env python3
"""Assemble and validate a host-side PRESIDENTOS Phase 7 bundle.

This tool never creates a flashable image and never writes to a device.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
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


def _safe_archive_name(name: str) -> str:
    normalized = name.replace("\\", "/")
    parts = normalized.split("/")
    if normalized.startswith("/") or any(part == ".." for part in parts):
        raise BundleError(f"unsafe archive member path: {name}")
    return normalized.removeprefix("./").rstrip("/")


def check_tar_gz(path: Path, required_member: str | None = None) -> None:
    try:
        with tarfile.open(path, "r:gz") as archive:
            members = archive.getmembers()
            if not members:
                raise BundleError(f"empty tar archive: {path}")
            names = set()
            for member in members:
                name = _safe_archive_name(member.name)
                if not name or name in names:
                    raise BundleError(f"empty or duplicate tar member: {member.name}")
                names.add(name)
            # CI rootfs artifacts are archived with the top-level "rootfs/"
            # directory; unit fixtures may contain the filesystem tree directly.
            accepted = {required_member, f"rootfs/{required_member}"} if required_member else set()
            if required_member and not (accepted & names):
                raise BundleError(f"{path} does not contain {required_member} (or rootfs/{required_member})")
        # Stream the compressed payload once to validate its gzip CRC without
        # repeatedly seeking through a large archive for every member.
        with gzip.open(path, "rb") as stream:
            while stream.read(1024 * 1024):
                pass
    except (tarfile.TarError, OSError, EOFError) as exc:
        raise BundleError(f"invalid gzip tar archive {path}: {exc}") from exc


def check_dtb(path: Path) -> dict[str, int]:
    data = path.read_bytes()
    if len(data) < 40 or data[:4] != bytes.fromhex("d00dfeed"):
        raise BundleError("DTB does not have a complete flattened device-tree header")
    fields = struct.unpack(">10I", data[:40])
    totalsize, off_struct, off_strings, off_reserve, version, last_comp = fields[1:7]
    if totalsize < 40 or totalsize > len(data):
        raise BundleError("DTB totalsize is outside the available file")
    if version < 16 or last_comp > version or last_comp > 17:
        raise BundleError("DTB header version fields are invalid")
    if not (40 <= off_struct < totalsize and 40 <= off_strings < totalsize
            and 40 <= off_reserve < totalsize):
        raise BundleError("DTB section offsets are outside the declared structure")
    return {"totalsize": totalsize, "version": version}


def check_newc_gzip(path: Path) -> dict[str, bool]:
    """Parse cpio newc headers and validate required initramfs entries."""
    found: set[str] = set()
    seen: set[str] = set()
    try:
        with gzip.open(path, "rb") as stream:
            data = stream.read()
    except (OSError, EOFError) as exc:
        raise BundleError(f"invalid gzip initramfs: {exc}") from exc
    offset = 0
    trailer_seen = False
    while offset + 110 <= len(data):
        header = data[offset:offset + 110]
        magic = header[:6]
        if magic not in (b"070701", b"070702"):
            raise BundleError("initramfs is not a cpio newc archive")
        try:
            fields = [int(header[i:i + 8], 16) for i in range(6, 110, 8)]
            filesize, namesize, checksum = fields[6], fields[11], fields[12]
        except ValueError as exc:
            raise BundleError("malformed cpio newc header") from exc
        offset += 110
        if namesize < 1 or offset + namesize > len(data):
            raise BundleError("invalid cpio filename length")
        raw_name = data[offset:offset + namesize]
        if raw_name[-1:] != b"\0" or b"\0" in raw_name[:-1]:
            raise BundleError("invalid cpio filename terminator")
        try:
            name = raw_name[:-1].decode("utf-8", "strict")
        except UnicodeDecodeError as exc:
            raise BundleError("cpio filename is not valid UTF-8") from exc
        offset = (offset + namesize + 3) & ~3
        if name == "TRAILER!!!":
            if filesize != 0:
                raise BundleError("cpio trailer must be empty")
            trailer_seen = True
            break
        normalized = _safe_archive_name(name)
        if not normalized or normalized in seen:
            raise BundleError(f"empty or duplicate cpio member: {name}")
        seen.add(normalized)
        if offset + filesize > len(data):
            raise BundleError("truncated cpio file data")
        payload = data[offset:offset + filesize]
        if magic == b"070702" and (sum(payload) & 0xFFFFFFFF) != checksum:
            raise BundleError(f"cpio checksum mismatch: {name}")
        found.add(normalized)
        offset = (offset + filesize + 3) & ~3
    if not trailer_seen:
        raise BundleError("cpio trailer is missing")
    if any(data[offset:]):
        raise BundleError("unexpected non-padding data after cpio trailer")
    if "init" not in found or "bin/busybox" not in found:
        raise BundleError("initramfs must contain init and bin/busybox")
    return {"init": True, "busybox": True}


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
    dtb_info = check_dtb(sources["kernel/mt8189-skywalker-tarkin.dtb"])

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
                "kernel": {"run_id": args.phase5_run_id, "commit": args.phase5_commit},
            },
            "validation": {
                "kernel_aarch64_image_magic": True,
                "tarkin_dtb_header": dtb_info,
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
    if not bundle.is_dir():
        raise BundleError(f"bundle directory does not exist: {bundle}")
    for relative in REQUIRED:
        require_file(bundle / relative)
    manifest_path = bundle / "manifest.json"
    status_path = bundle / "PHASE7-STATUS.txt"
    sums_path = bundle / "SHA256SUMS"
    for path in (manifest_path, status_path, sums_path):
        require_file(path)

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BundleError(f"invalid manifest JSON: {exc}") from exc
    if not isinstance(manifest, dict) or manifest.get("format") != "presidentos-phase7-bundle-v1":
        raise BundleError("unsupported manifest format")
    if (manifest.get("architecture") != "aarch64"
            or manifest.get("bootable") is not False
            or manifest.get("deployable") is not False):
        raise BundleError("manifest architecture/bootability fields are invalid")

    sources = manifest.get("sources")
    if not isinstance(sources, dict):
        raise BundleError("manifest source provenance is missing")
    phase5 = sources.get("phase5")
    phase6 = sources.get("phase6")
    kernel = sources.get("kernel")
    for label, source in (("phase5", phase5), ("phase6", phase6), ("kernel", kernel)):
        if not isinstance(source, dict):
            raise BundleError(f"manifest {label} provenance is malformed")
        run_id = source.get("run_id")
        commit = source.get("commit")
        if not isinstance(run_id, str) or not run_id.isdigit():
            raise BundleError(f"manifest {label} run ID is invalid")
        if not isinstance(commit, str) or re.fullmatch(r"[0-9a-f]{40}", commit) is None:
            raise BundleError(f"manifest {label} commit SHA is invalid")
    if kernel != phase5:
        raise BundleError("kernel provenance must match the Phase 5 integration artifact")
    if phase5["commit"] != phase6["commit"]:
        raise BundleError("Phase 5 and Phase 6 artifacts must come from the same source commit")

    listed_items = manifest.get("files")
    if not isinstance(listed_items, list):
        raise BundleError("manifest files must be a list")
    listed = {}
    for item in listed_items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise BundleError("malformed manifest file entry")
        relative = item["path"]
        if relative in listed or relative not in REQUIRED:
            raise BundleError(f"unexpected or duplicate manifest file entry: {relative}")
        listed[relative] = item
    if set(listed) != set(REQUIRED):
        raise BundleError("manifest does not list exactly the required bundle files")

    image_data = (bundle / "kernel/Image").read_bytes()
    if len(image_data) < 64 or image_data[0x38:0x3C] != b"ARM\x64":
        raise BundleError("kernel Image does not have the AArch64 Linux Image magic")
    dtb_info = check_dtb(bundle / "kernel/mt8189-skywalker-tarkin.dtb")
    check_tar_gz(bundle / "kernel/modules-root.tar.gz")
    check_tar_gz(bundle / "rootfs/rootfs-arm64.tar.gz", "etc/presidentos-release")
    initramfs_info = check_newc_gzip(bundle / "initramfs/initramfs-arm64.cpio.gz")

    for relative in REQUIRED:
        path = bundle / relative
        item = listed[relative]
        if (item.get("sha256") != sha256(path)
                or item.get("size_bytes") != path.stat().st_size):
            raise BundleError(f"manifest mismatch for {relative}")

    try:
        checksum_lines = sums_path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise BundleError("SHA256SUMS is not valid UTF-8") from exc
    checksums = {}
    for line in checksum_lines:
        match = re.fullmatch(r"([0-9a-f]{64})  ([A-Za-z0-9._/-]+)", line)
        if not match:
            raise BundleError("malformed SHA256SUMS entry")
        digest, relative = match.groups()
        if relative.startswith("/") or ".." in Path(relative).parts or relative in checksums:
            raise BundleError(f"unsafe or duplicate SHA256SUMS path: {relative}")
        checksums[relative] = digest

    expected = set(REQUIRED) | {"manifest.json", "PHASE7-STATUS.txt"}
    if set(checksums) != expected:
        raise BundleError("SHA256SUMS does not cover exactly the bundle payload and metadata")
    for relative, digest in checksums.items():
        path = bundle / relative
        require_file(path)
        if sha256(path) != digest:
            raise BundleError(f"SHA256SUMS mismatch for {relative}")

    validation = manifest.get("validation")
    if not isinstance(validation, dict):
        raise BundleError("manifest validation section is missing")
    if (validation.get("kernel_aarch64_image_magic") is not True
            or validation.get("tarkin_dtb_header") != dtb_info
            or validation.get("modules_tar_gz") is not True
            or validation.get("rootfs_tar_gz_with_presidentos_marker") is not True
            or validation.get("initramfs_cpio_newc_gzip") is not True
            or validation.get("initramfs_contents") != initramfs_info):
        raise BundleError("manifest validation results do not match inspected files")

    status = status_path.read_text(encoding="utf-8")
    for required_line in ("BOOTABLE=NO", "DEPLOYABLE=NO", "FLASHABLE=NO", "HARDWARE_TESTED=NO"):
        if required_line not in status.splitlines():
            raise BundleError(f"status report is missing {required_line}")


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
