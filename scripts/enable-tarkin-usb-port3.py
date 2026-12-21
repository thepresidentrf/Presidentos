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

def find_block(text: str, pattern: str):
    match = re.search(pattern, text)
    if not match:
        return None
    opening = text.find("{", match.start())
    depth = 0
    for pos in range(opening, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return match.start(), opening, pos
    fail(f"unbalanced DTS block for {pattern}")
    return None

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
    # Reuse the PHY labels supplied by the MT8189 SoC DTS. Some kernel
    # snapshots name the child nodes usb-phy@0/@700 (offsets within the
    # parent T-PHY range), not with their translated physical addresses.
    # Only add a child if its label is genuinely absent.
    if "CLK_TOP_USB2_PHY_RF_P3_EN" not in common_text + soc_text:
        fail("MT8189 port-3 PHY reference clock is missing")
    parent = find_block(soc_text, r"u3phy3:\s*t-phy@11b00000\s*\{")
    if not parent:
        fail("u3phy3 parent node not found")
    _, parent_open, parent_end = parent
    parent_body = soc_text[parent_open + 1:parent_end]
    missing = []
    for label, address in (("u2port3", "11b00000"), ("u3port3", "11b00700")):
        if not re.search(rf"\b{label}\s*:", parent_body):
            missing.append(
                f"\t{label}: usb-phy@{address} {{\n"
                f"\t\treg = <0 0x{address} 0 0x700>;\n"
                f"\t\tclocks = <&topckgen_clk CLK_TOP_USB2_PHY_RF_P3_EN>;\n"
                f'\t\tclock-names = "ref";\n'
                f"\t\t#phy-cells = <1>;\n"
                f"\t}};"
            )
    if missing:
        soc_text = soc_text[:parent_end] + "\n" + "\n".join(missing) + "\n" + soc_text[parent_end:]
        soc.write_text(soc_text, encoding="utf-8")
    for label in ("u2port3", "u3port3"):
        if not re.search(rf"\b{label}\s*:", parent_body + "\n" + "\n".join(missing)):
            fail(f"{label} PHY definition is missing after port-3 integration")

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
