#!/usr/bin/env python3
"""Enable only the MT8189 USB3 port proven active on Google Tarkin/CM1406.

The live ChromeOS DTB supplied for this board shows xhci3 (0x11260000)
using u2port3 (phandle 0x52) and u3port3 (phandle 0x53), both under
u3phy3 (0x11b00000). This script changes only the two parent status
properties to match the live board tree; it does not invent routing,
clocks, regulators, interrupts, or PHY references.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import sys

def fail(message: str) -> None:
    print(f"FAIL: {message}", file=sys.stderr)
    raise SystemExit(1)

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True,
                        help="patched Linux source tree")
    args = parser.parse_args()
    dts_dir = args.source / "arch/arm64/boot/dts/mediatek"
    board = dts_dir / "mt8189-skywalker-tarkin.dts"
    common = dts_dir / "mt8189-skywalker.dtsi"
    soc = dts_dir / "mt8189.dtsi"
    for path in (board, common, soc):
        if not path.is_file():
            fail(f"required DTS file missing: {path}")

    board_text = board.read_text(encoding="utf-8")
    common_text = common.read_text(encoding="utf-8")
    soc_text = soc.read_text(encoding="utf-8")

    # Confirm the SoC labels and their expected addresses/PHY relationship.
    if not re.search(r"xhci3:\s*usb@11260000", soc_text):
        fail("xhci3 label/address does not match expected MT8189 USB controller")
    if not re.search(r"u3phy3:\s*t-phy@11b00000", soc_text):
        fail("u3phy3 label/address does not match expected MT8189 T-PHY")
    xhci = re.search(r"xhci3:\s*usb@11260000\s*\\{(.*?)\\n\\s*};", soc_text, re.S)
    if not xhci or not re.search(r"phys\s*=\s*<\s*&u2port3\s+PHY_TYPE_USB2\s*>\s*,\s*<\s*&u3port3\s+PHY_TYPE_USB3\s*>", xhci.group(1), re.S):
        fail("xhci3 does not reference the expected u2port3/u3port3 PHY pair")
    if not re.search(r"u2port3:\s*usb-phy@11b00000", soc_text) or not re.search(r"u3port3:\s*usb-phy@11b00700", soc_text):
        fail("USB PHY3 child nodes are missing or at unexpected addresses")

    additions = []
    for label in ("xhci3", "u3phy3"):
        pattern = rf"&{label}\s*\\{{(.*?)\\n\\}};"
        match = re.search(pattern, board_text, re.S)
        if match:
            if re.search(r'\bstatus\s*=\s*"disabled"', match.group(1)):
                replacement = match.group(1).replace('status = "disabled";', 'status = "okay";')
                board_text = board_text[:match.start(1)] + replacement + board_text[match.end(1):]
            elif re.search(r'\bstatus\s*=\s*"okay"', match.group(1)):
                continue
            else:
                fail(f"&{label} already has an override without an explicit status; inspect manually")
        else:
            additions.append(f'&{label} {{\n\tstatus = "okay";\n}};')
    if additions:
        board_text = board_text.rstrip() + "\n\n/* USB port verified against the live ChromeOS DTB on CM1406. */\n" + "\n\n".join(additions) + "\n"
    board.write_text(board_text, encoding="utf-8")
    print("Tarkin USB board overlay applied:")
    print("- xhci3 @ 0x11260000: status okay")
    print("- u3phy3 @ 0x11b00000: status okay")
    print("- u2port3 @ 0x11b00000 and u3port3 @ 0x11b00700: unchanged, linked by existing phys references")
    print("No other USB controllers, PHYs, Type-C routing, regulators, or firmware settings changed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
