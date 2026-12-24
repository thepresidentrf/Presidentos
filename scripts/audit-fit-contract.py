#!/usr/bin/env python3
"""Audit externally established FIT/Depthcharge metadata; never builds or signs a FIT.

The input is evidence collected from the exact target firmware build. Missing
or unverified evidence is reported as BLOCKED, never guessed from board IDs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

FORMAT = "presidentos-fit-contract-evidence-v1"
REQUIRED_TOP = ("firmware", "board", "fit", "configurations", "images")


class EvidenceError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def audit(data: object) -> dict:
    findings: list[str] = []
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise EvidenceError(f"input must be a JSON object with format={FORMAT!r}")
    for key in REQUIRED_TOP:
        if key not in data:
            raise EvidenceError(f"missing top-level field: {key}")

    firmware = data["firmware"]
    board = data["board"]
    fit = data["fit"]
    configs = data["configurations"]
    images = data["images"]
    if not all(isinstance(x, dict) for x in (firmware, board, fit)):
        raise EvidenceError("firmware, board and fit must be JSON objects")
    if not isinstance(configs, list) or not isinstance(images, dict):
        raise EvidenceError("configurations must be a list and images an object")

    firmware_verified = firmware.get("exact_target_build_verified") is True
    firmware_sha = firmware.get("build_or_fit_sha256")
    if not firmware_verified:
        findings.append("Exact target firmware/FIT provenance is not verified.")
    if not isinstance(firmware_sha, str) or re.fullmatch(r"[0-9a-f]{64}", firmware_sha) is None:
        findings.append("No valid SHA-256 provenance for the inspected firmware/FIT.")

    if board.get("part") != "Tarkin":
        findings.append("Board part is not explicitly established as Tarkin.")
    for field in ("board_id", "sku_id"):
        value = board.get(field)
        if not isinstance(value, int) or value < 0:
            findings.append(f"Runtime {field} is missing; compatible ranking cannot be confirmed.")

    expected = board.get("depthcharge_compatible_priority")
    if not isinstance(expected, list) or not expected or any(not isinstance(x, str) or not x for x in expected):
        findings.append("Depthcharge compatible priority list is not supplied as observed evidence.")
        expected = []

    default = fit.get("default_configuration")
    config_names = {c.get("name") for c in configs if isinstance(c, dict)}
    if not isinstance(default, str) or default not in config_names:
        findings.append("FIT default configuration is missing or does not name a listed configuration.")

    valid_configs = []
    for config in configs:
        if not isinstance(config, dict):
            continue
        name, kernel, fdt = config.get("name"), config.get("kernel"), config.get("fdt")
        compatible = config.get("compatible")
        if not isinstance(name, str) or not isinstance(kernel, str) or not isinstance(fdt, str):
            continue
        if kernel not in images or fdt not in images:
            continue
        if not isinstance(compatible, list) or not all(isinstance(x, str) for x in compatible):
            continue
        valid_configs.append((name, compatible))

    if not valid_configs:
        findings.append("No configuration references existing kernel and FDT image nodes.")
    matched = []
    for candidate in expected:
        for name, compats in valid_configs:
            if candidate in compats:
                matched.append((candidate, name))
        if matched:
            break
    if not matched:
        findings.append("No FIT configuration matches the supplied Depthcharge compatible priority.")

    # A successful metadata match is still explicitly not a bootability result.
    metadata_blocked = bool(findings)
    findings.append("FIT metadata audit alone cannot prove external-boot acceptance or hardware boot.")
    return {
        "format": "presidentos-phase8-fit-audit-v1",
        "status": "BLOCKED" if metadata_blocked else "METADATA_MATCHED_NOT_BOOTABLE",
        "bootable": False,
        "deployable": False,
        "firmware_modified": False,
        "chromebook_storage_written": False,
        "matched_configuration": ({"compatible": matched[0][0], "name": matched[0][1]} if matched else None),
        "findings": findings,
        "next_evidence_required": [
            "independent confirmation that this exact firmware accepts the external boot route",
            "validated kernel/FDT/ramdisk nodes and memory handoff constraints",
            "board-specific USB host-controller and storage validation",
            "reviewed non-destructive test plan",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="JSON evidence file extracted from the exact target firmware")
    parser.add_argument("--report", type=Path, help="write JSON report to this path")
    parser.add_argument("--require-metadata-match", action="store_true",
                        help="return exit status 2 unless metadata matching is complete")
    args = parser.parse_args()
    try:
        data = json.loads(args.evidence.read_text(encoding="utf-8"))
        report = audit(data)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, EvidenceError) as exc:
        print(f"FIT audit input error: {exc}", file=sys.stderr)
        return 1
    rendered = json.dumps(report, indent=2) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    if args.require_metadata_match and report["status"] != "METADATA_MATCHED_NOT_BOOTABLE":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
