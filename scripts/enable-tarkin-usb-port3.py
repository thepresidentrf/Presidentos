#!/usr/bin/env python3
"""Enable only the MT8189 USB3 port proven active on Google Tarkin/CM1406."""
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
    parser.add_argument("--source", type=Path, required=True)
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

    if not re.search(r"xhci3:\s*usb@11260000", soc_text):
        fail("xhci3 label/address does not match expected MT8189 USB controller")
    if not re.search(r"u3phy3:\s*t-phy@11b00000", soc_text):
        fail("u3phy3 label/address does not match expected MT8189 T-PHY")
    xhci = re.search(r"xhci3:\s*usb@11260000\s*\{(.*?)\n\s*};", soc_text, re.S)
    if not xhci or not re.search(
        r"phys\s*=\s*<\s*&u2port3\s+PHY_TYPE_USB2\s*>\s*,\s*<\s*&u3port3\s+PHY_TYPE_USB3\s*>",
        xhci.group(1), re.S
    ):
        fail("xhci3 does not reference the expected u2port3/u3port3 PHY pair")
    # PHY child definitions may live in a shared include rather than mt8189.dtsi.
    all_dts = "\n".join(path.read_text(encoding="utf-8") for path in dts_dir.rglob("*.dts*"))
    if not re.search(r"u2port3:\s*usb-phy@11b00000", all_dts):
        fail("USB2 PHY3 label/address missing from the combined MT8189 DTS includes")
    if not re.search(r"u3port3:\s*usb-phy@11b00700", all_dts):
        fail("USB3 PHY3 label/address missing from the combined MT8189 DTS includes")

    additions = []
    for label in ("xhci3", "u3phy3"):
        pattern = rf"&{label}\s*\{{(.*?)\n\}};"
        match = re.search(pattern, board_text, re.S)
        if match:
            body = match.group(1)
            if re.search(r'\bstatus\s*=\s*"disabled"', body):
                replacement = re.sub(r'status\s*=\s*"disabled"', 'status = "okay"', body)
                board_text = board_text[:match.start(1)] + replacement + board_text[match.end(1):]
            elif re.search(r'\bstatus\s*=\s*"okay"', body):
                continue
            else:
                fail(f"&{label} already has an override without explicit status")
        else:
            additions.append(f'&{label} {{\n\tstatus = "okay";\n}};')
    if additions:
        board_text = board_text.rstrip() + "\n\n/* USB port verified against live ChromeOS DTB on CM1406. */\n"
        board_text += "\n\n".join(additions) + "\n"
    board.write_text(board_text, encoding="utf-8")
    print("Tarkin USB overlay applied: xhci3@11260000 + u3phy3@11b00000 enabled.")
    print("Existing phys references to u2port3@11b00000 and u3port3@11b00700 retained.")
    print("No other controllers, PHYs, Type-C routing, regulators, or firmware changed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
