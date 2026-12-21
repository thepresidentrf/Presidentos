#!/usr/bin/env python3
"""Read a compiled flattened device tree and report Tarkin USB readiness evidence.

This is an evidence report, not a board-port enablement tool. It never edits a
DTB and never infers which controller is wired to the Chromebook's connector.
"""
from __future__ import annotations
import argparse
import struct
from pathlib import Path

FDT_MAGIC = 0xD00DFEED
FDT_BEGIN_NODE, FDT_END_NODE, FDT_PROP, FDT_NOP, FDT_END = 1, 2, 3, 4, 9


def parse_dtb(path: Path) -> list[tuple[str, dict[str, bytes]]]:
    data = path.read_bytes()
    if len(data) < 40:
        raise ValueError("DTB is shorter than its 40-byte header")
    (magic, total, off_struct, off_strings, _off_rsv, version, _last,
     _boot, size_strings, size_struct) = struct.unpack(">10I", data[:40])
    if magic != FDT_MAGIC or total > len(data) or version < 16:
        raise ValueError("invalid or unsupported flattened device tree header")
    strings = data[off_strings:off_strings + size_strings]
    struct_end = off_struct + size_struct
    if struct_end > total or off_strings + size_strings > total:
        raise ValueError("DTB block bounds exceed total size")

    def string_at(offset: int) -> str:
        if offset >= len(strings):
            raise ValueError(f"property name offset {offset} is out of range")
        end = strings.find(b"\0", offset)
        if end < 0:
            raise ValueError("unterminated property name")
        return strings[offset:end].decode("ascii", errors="replace")

    pos = off_struct
    stack: list[str] = []
    nodes: list[tuple[str, dict[str, bytes]]] = []
    while pos + 4 <= struct_end:
        token = struct.unpack(">I", data[pos:pos + 4])[0]
        pos += 4
        if token == FDT_BEGIN_NODE:
            end = data.find(b"\0", pos, struct_end)
            if end < 0:
                raise ValueError("unterminated node name")
            name = data[pos:end].decode("ascii", errors="replace")
            pos = (end + 4) & ~3
            stack.append(name)
            nodes.append(("/" + "/".join(x for x in stack if x), {}))
        elif token == FDT_END_NODE:
            if not stack:
                raise ValueError("unbalanced FDT_END_NODE")
            stack.pop()
        elif token == FDT_PROP:
            if pos + 8 > struct_end:
                raise ValueError("truncated property header")
            length, nameoff = struct.unpack(">II", data[pos:pos + 8])
            pos += 8
            value = data[pos:pos + length]
            if len(value) != length:
                raise ValueError("truncated property value")
            pos = (pos + length + 3) & ~3
            if not nodes:
                raise ValueError("property outside a node")
            nodes[-1][1][string_at(nameoff)] = value
        elif token == FDT_NOP:
            continue
        elif token == FDT_END:
            return nodes
        else:
            raise ValueError(f"unknown FDT token {token} at offset {pos - 4}")
    raise ValueError("missing FDT_END token")


def strings(prop: bytes | None) -> list[str]:
    if prop is None:
        return []
    return [x.decode("ascii", errors="replace") for x in prop.rstrip(b"\0").split(b"\0") if x]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dtb", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    nodes = parse_dtb(args.dtb)
    by_path = dict(nodes)

    controllers = []
    usb_phys = []
    for path, props in nodes:
        compat = strings(props.get("compatible"))
        status = strings(props.get("status"))
        state = status[0] if status else "okay (implicit)"
        if any("mt8189-mtu3" in x or "mt8189-xhci" in x for x in compat):
            controllers.append((path, state, ", ".join(compat)))
        if any("mt8189-tphy" in x or "mt8189-xsphy" in x for x in compat):
            prefix = path + "/"
            if any(p.startswith(prefix) and p[len(prefix):].split("/")[0].startswith("usb-phy@")
                   for p, _ in nodes):
                usb_phys.append((path, state, ", ".join(compat)))

    enabled_controllers = [x for x in controllers if x[1] in ("okay", "ok", "okay (implicit)")]
    enabled_phys = [x for x in usb_phys if x[1] in ("okay", "ok", "okay (implicit)")]

    # Validate the exact CM1406 port-3 path observed in the live ChromeOS DTB.
    node_map = dict(nodes)
    xhci3_path = "/soc/usb@11260000"
    tphy3_path = "/soc/t-phy@11b00000"
    def child_by_unit(parent: str, units: tuple[str, ...]) -> dict[str, bytes]:
        prefix = parent.rstrip("/") + "/"
        for path, props in nodes:
            if path.startswith(prefix) and path.count("/") == prefix.count("/") and path.rsplit("/", 1)[-1] in units:
                return props
        return {}
    # MT8189 DTS expresses child PHY addresses as offsets within the T-PHY
    # range (usb-phy@0 and usb-phy@700), while live DT reads show translated
    # physical addresses 0x11b00000 and 0x11b00700.
    u2port3_props = ("usb-phy@0", "usb-phy@11b00000")
    u3port3_props = ("usb-phy@700", "usb-phy@11b00700")
    def cell(prop: bytes | None) -> int | None:
        return struct.unpack(">I", prop)[0] if prop is not None and len(prop) == 4 else None
    xhci3 = node_map.get(xhci3_path, {})
    tphy3 = node_map.get(tphy3_path, {})
    u2port3 = child_by_unit(tphy3_path, u2port3_props)
    u3port3 = child_by_unit(tphy3_path, u3port3_props)
    phys_cells = list(struct.unpack(f">{len(xhci3.get('phys', b'')) // 4}I", xhci3["phys"])) if xhci3.get("phys") and len(xhci3["phys"]) % 4 == 0 else []
    expected_phys = [cell(u2port3.get("phandle")), 3, cell(u3port3.get("phandle")), 4]
    port3_match = (
        bool(xhci3) and bool(tphy3) and bool(u2port3) and bool(u3port3)
        and (strings(xhci3.get("status")) or ["okay"])[0] in ("okay", "ok")
        and (strings(tphy3.get("status")) or ["okay"])[0] in ("okay", "ok")
        and all(value is not None for value in expected_phys)
        and phys_cells == expected_phys
    )
    lines = [
        "PRESIDENTIOS Tarkin compiled-DTB USB audit",
        f"DTB: {args.dtb.name}",
        f"USB controller nodes found: {len(controllers)}",
        f"USB controller nodes enabled: {len(enabled_controllers)}",
    ]
    for path, state, compat in controllers:
        lines.append(f"CONTROLLER {state}: {path} [{compat}]")
    lines += [
        f"USB PHY parent nodes found: {len(usb_phys)}",
        f"USB PHY parent nodes enabled: {len(enabled_phys)}",
    ]
    for path, state, compat in usb_phys:
        lines.append(f"USB_PHY {state}: {path} [{compat}]")
    lines += [
        f"CM1406_PORT3_LIVE_TREE_MATCH={ 'YES' if port3_match else 'NO' }",
        f"CM1406_XHCI3_PHYS_CELLS={phys_cells}",
        f"CM1406_EXPECTED_PHYS_CELLS={expected_phys}",
    ]
    if not controllers:
        verdict = "INVALID_DTB_NO_MT8189_USB_CONTROLLER_NODES"
    elif not enabled_controllers:
        verdict = "NOT_READY_ALL_USB_CONTROLLERS_DISABLED"
    elif not enabled_phys:
        verdict = "NOT_READY_ALL_USB_PHY_PARENTS_DISABLED"
    elif port3_match:
        verdict = "CM1406_PORT3_DTB_MATCHES_LIVE_TREE_RUNTIME_TEST_REQUIRED"
    else:
        verdict = "REQUIRES_BOARD_PORT_MAPPING_AND_HARDWARE_VALIDATION"
    lines += [
        f"USB_DTB_VERDICT={verdict}",
        "USB_HOST_BOOT_READY=NO",
        "NOTE=This audit does not identify the Chromebook connector-to-controller mapping.",
        "NOTE=An enabled SoC controller is not proof of correct PHY, regulator, clock,",
        "NOTE=interrupt, Type-C routing, or successful physical USB enumeration.",
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
