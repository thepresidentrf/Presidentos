#!/usr/bin/env python3
"""Merge and audit upstream Depthcharge Tarkin config fragments; no build/install."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

DEPTHCHARGE_COMMIT = "092fd201fa49e5e1dd52afd9b58c574889ef77b1"
FRAGMENTS = (
    "configs/config.baseboard.skywalker",
    "configs/config.tarkin",
)
REQUIRED = {
    "CONFIG_ARCH_ARM": "y",
    "CONFIG_ARCH_ARM_V8": "y",
    "CONFIG_BOARD_DIR": '"skywalker"',
    "CONFIG_DRIVER_BUS_I2C_MT8189": "y",
    "CONFIG_DRIVER_GPIO_MT8189": "y",
    "CONFIG_DRIVER_STORAGE_MMC_MTK": "y",
    "CONFIG_DRIVER_VIDEO_MTK": "y",
    "CONFIG_DRIVER_EC_TPS6699X": "y",
    "CONFIG_DRIVER_INPUT_MKBP_KEYMATRIX_STANDARD_V30": "y",
    "CONFIG_USE_PANEL_BOE_NV140FHM": "y",
}

def parse_fragment(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith("CONFIG_") or "=" not in line:
            raise ValueError(f"{path}:{number}: unsupported config line: {raw}")
        key, value = line.split("=", 1)
        if not re.fullmatch(r"CONFIG_[A-Z0-9_]+", key):
            raise ValueError(f"{path}:{number}: invalid symbol name: {key}")
        if key in values and values[key] != value:
            raise ValueError(f"{path}:{number}: conflicting duplicate {key}")
        values[key] = value
    return values

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("depthcharge_tree", type=Path)
    parser.add_argument("--output", type=Path, default=Path("out/depthcharge-phase2"))
    args = parser.parse_args()
    root = args.depthcharge_tree.resolve()
    if not (root / "Makefile").is_file() or not (root / "Kconfig").is_file():
        raise SystemExit("Not a Depthcharge source checkout.")
    revision = subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != DEPTHCHARGE_COMMIT:
        raise SystemExit(
            f"Wrong Depthcharge revision: expected {DEPTHCHARGE_COMMIT}, got {revision}"
        )

    merged: dict[str, str] = {}
    for relative in FRAGMENTS:
        path = root / relative
        if not path.is_file():
            raise SystemExit(f"Missing upstream config fragment: {relative}")
        for key, value in parse_fragment(path).items():
            if key in merged and merged[key] != value:
                raise SystemExit(f"Conflicting fragments for {key}: {merged[key]} vs {value}")
            merged[key] = value

    missing = {key: value for key, value in REQUIRED.items() if merged.get(key) != value}
    if missing:
        raise SystemExit(f"Required Tarkin settings missing or incorrect: {missing}")

    defined: set[str] = set()
    for kconfig in root.rglob("Kconfig"):
        try:
            content = kconfig.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        defined.update(re.findall(r"^\s*(?:menu)?config\s+(\w+)", content, re.MULTILINE))
    unknown = sorted(key for key in merged if key.removeprefix("CONFIG_") not in defined)
    if unknown:
        raise SystemExit("Config symbols not defined by this Depthcharge tree: " + ", ".join(unknown))

    board_kconfig = (root / "src/board/Kconfig").read_text(encoding="utf-8")
    board_makefile = (root / "src/board/skywalker/Makefile.inc").read_text(encoding="utf-8")
    if 'if BOARD_DIR = "skywalker"' not in board_kconfig:
        raise SystemExit("Depthcharge does not source the Skywalker board Kconfig.")
    if "board.c" not in board_makefile or "panel_boe_nv140fhm.c" not in board_makefile:
        raise SystemExit("Skywalker board build rules do not include expected Tarkin sources.")
    for relative in (
        "src/board/skywalker/board.c",
        "src/board/skywalker/panel_boe_nv140fhm.c",
        "src/board/skywalker/include/variant.h",
    ):
        if not (root / relative).is_file():
            raise SystemExit(f"Missing required Skywalker source: {relative}")

    args.output.mkdir(parents=True, exist_ok=True)
    config_path = args.output / "depthcharge-tarkin.config"
    config_path.write_text(
        "# Generated from pinned upstream Depthcharge config fragments.\n"
        + "".join(f"{key}={merged[key]}\n" for key in sorted(merged)),
        encoding="utf-8",
    )
    manifest = {
        "component": "Depthcharge",
        "upstream_commit": revision,
        "fragments": list(FRAGMENTS),
        "symbols": len(merged),
        "mode": "static Kconfig/source audit; no Kconfig resolution or compilation",
        "output": config_path.name,
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Validated {len(merged)} Depthcharge settings from {len(FRAGMENTS)} fragments.")
    print("Static symbol/source checks passed; no Depthcharge binary was built.")
    print(f"Output: {config_path}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
