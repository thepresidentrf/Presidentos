#!/usr/bin/env python3
"""Report Depthcharge FIT compatible-string candidates for a Tarkin device.

This is a planning/inspection helper only. It does not inspect a FIT, select a
configuration, modify firmware, or prove that an image is bootable.
"""
from __future__ import annotations

import argparse
import re


def candidates(part: str, board_id: int, sku_id: int) -> list[str]:
    if not part or not re.fullmatch(r"[A-Za-z0-9_-]+", part):
        raise ValueError("part must contain only letters, digits, '_' or '-'")
    if not 0 <= board_id <= 0xFFFF:
        raise ValueError("board-id must be between 0 and 65535")
    if not 0 <= sku_id <= 0xFFFF:
        raise ValueError("sku-id must be between 0 and 65535")

    # Match Depthcharge's fit_add_default_compats() normalization.
    part = part.replace("_", "-").lower()
    return [
        f"google,{part}-rev{board_id}-sku{sku_id}",
        f"google,{part}-rev{board_id}",
        f"google,{part}-sku{sku_id}",
        f"google,{part}",
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", default="tarkin")
    parser.add_argument("--board-id", type=int, required=True)
    parser.add_argument("--sku-id", type=int, required=True)
    args = parser.parse_args()
    try:
        values = candidates(args.part, args.board_id, args.sku_id)
    except ValueError as exc:
        parser.error(str(exc))
    print("Depthcharge FIT compatible candidates (priority order):")
    for index, value in enumerate(values, 1):
        print(f"{index}. {value}")
    print("NOTE: candidates only; the FIT must actually contain a matching configuration.")
    print("NOTE: this does not validate the FIT default, kernel, FDT, ramdisk, or boot handoff.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
