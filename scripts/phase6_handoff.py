#!/usr/bin/env python3
"""Create and validate PRESIDENTOS Phase 6 handoff manifests (host-side only)."""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import tarfile
from pathlib import Path, PurePosixPath
import sys

SCHEMA_VERSION = 1
REQUIRED = {
    "kernel": "kernel/Image",
    "dtb": "kernel/mt8189-skywalker-tarkin.dtb",
    "initramfs": "initramfs/initramfs-arm64.cpio.gz",
    "rootfs": "rootfs/rootfs-arm64.tar.gz",
}


class HandoffError(Exception):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_bundle_file(root: Path, relative: str) -> Path:
    rel = PurePosixPath(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise HandoffError(f"unsafe artifact path: {relative}")
    candidate = root.joinpath(*rel.parts)
    if not candidate.is_file() or candidate.is_symlink():
        raise HandoffError(f"missing or unsafe artifact: {relative}")
    try:
        candidate.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise HandoffError(f"artifact escapes bundle: {relative}") from exc
    if candidate.stat().st_size == 0:
        raise HandoffError(f"empty artifact: {relative}")
    return candidate


def inspect_rootfs(path: Path) -> None:
    try:
        with tarfile.open(path, "r:gz") as archive:
            entries = {}
            for member in archive.getmembers():
                raw_name = member.name
                while raw_name.startswith("./"):
                    raw_name = raw_name[2:]
                member_path = PurePosixPath(raw_name)
                if member_path.is_absolute() or ".." in member_path.parts:
                    raise HandoffError(f"unsafe path in rootfs archive: {member.name}")
                name = str(member_path).rstrip("/")
                if not name:
                    continue
                if name in entries:
                    raise HandoffError(f"duplicate path in rootfs archive: {name}")
                entries[name] = member
                if member.issym() or member.islnk():
                    link = PurePosixPath(member.linkname)
                    if link.is_absolute() or ".." in link.parts:
                        raise HandoffError(f"unsafe link in rootfs archive: {member.name}")
            for required in ("etc/presidentos-release", "etc/presidentos/build-info"):
                if required not in entries or not entries[required].isfile():
                    raise HandoffError(f"rootfs archive lacks regular file {required}")
    except (tarfile.TarError, OSError) as exc:
        raise HandoffError(f"invalid rootfs tar.gz: {exc}") from exc


def inspect_initramfs(path: Path) -> None:
    try:
        with gzip.open(path, "rb") as stream:
            magic = stream.read(6)
    except (OSError, EOFError) as exc:
        raise HandoffError(f"invalid gzip initramfs: {exc}") from exc
    if magic not in (b"070701", b"070702"):
        raise HandoffError("initramfs is not a gzip-compressed cpio-newc archive")


def build_manifest(bundle: Path, root_device_source: str,
                   root_device_identifier: str, root_device_verified: bool) -> dict:
    if not root_device_verified:
        raise HandoffError("root-device metadata is not verified; refusing to guess")
    if not root_device_source.strip() or not root_device_identifier.strip():
        raise HandoffError("root-device source and identifier must be explicit")
    artifacts = {}
    for key, relative in REQUIRED.items():
        path = safe_bundle_file(bundle, relative)
        artifacts[key] = {
            "path": relative,
            "size_bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        }
    inspect_rootfs(bundle / REQUIRED["rootfs"])
    inspect_initramfs(bundle / REQUIRED["initramfs"])
    return {
        "schema_version": SCHEMA_VERSION,
        "architecture": "aarch64",
        "board_target": "google-tarkin-mt8189",
        "bootability": "not-asserted",
        "artifacts": artifacts,
        "root_device": {
            "source": root_device_source.strip(),
            "identifier": root_device_identifier.strip(),
            "verified": True,
        },
        "scope": "host-side-handoff-validation-only",
    }


def validate_manifest(bundle: Path, manifest_path: Path) -> dict:
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HandoffError(f"cannot read manifest: {exc}") from exc
    if manifest.get("schema_version") != SCHEMA_VERSION:
        raise HandoffError("unsupported manifest schema_version")
    if manifest.get("architecture") != "aarch64":
        raise HandoffError("manifest architecture must be aarch64")
    if manifest.get("board_target") != "google-tarkin-mt8189":
        raise HandoffError("unexpected board_target")
    root_device = manifest.get("root_device")
    if not isinstance(root_device, dict) or root_device.get("verified") is not True:
        raise HandoffError("root-device metadata is missing or unverified")
    if not all(isinstance(root_device.get(k), str) and root_device[k].strip()
               for k in ("source", "identifier")):
        raise HandoffError("root-device source and identifier must be explicit")
    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise HandoffError("manifest artifacts object is missing")
    for key, expected_path in REQUIRED.items():
        entry = artifacts.get(key)
        if not isinstance(entry, dict) or entry.get("path") != expected_path:
            raise HandoffError(f"missing or unexpected {key} artifact entry")
        path = safe_bundle_file(bundle, expected_path)
        if entry.get("size_bytes") != path.stat().st_size:
            raise HandoffError(f"{key} size mismatch")
        if entry.get("sha256") != sha256_file(path):
            raise HandoffError(f"{key} SHA-256 mismatch")
    inspect_rootfs(bundle / REQUIRED["rootfs"])
    inspect_initramfs(bundle / REQUIRED["initramfs"])
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    create = sub.add_parser("create", help="create a manifest for an existing handoff bundle")
    create.add_argument("--bundle-dir", type=Path, required=True)
    create.add_argument("--output", type=Path, required=True)
    create.add_argument("--root-device-source", required=True)
    create.add_argument("--root-device-id", required=True)
    create.add_argument("--root-device-verified", action="store_true")
    validate = sub.add_parser("validate", help="validate a bundle without modifying it")
    validate.add_argument("--bundle-dir", type=Path, required=True)
    validate.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "create":
            manifest = build_manifest(args.bundle_dir, args.root_device_source,
                                      args.root_device_id, args.root_device_verified)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            print(f"Phase 6 manifest written: {args.output}")
        else:
            validate_manifest(args.bundle_dir, args.manifest)
            print("Phase 6 handoff bundle: VALID (host-side checks only)")
        return 0
    except HandoffError as exc:
        print(f"PHASE 6 ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
