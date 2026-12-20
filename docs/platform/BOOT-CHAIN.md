# Chromebook boot chain — PRESIDENTOS

**Status:** source trace in progress; CI packaging validated; no device boot test and no bootable USB image.

## Platform boundary

PRESIDENTOS targets an ASUS Chromebook CM1406 / Google Tarkin platform using MediaTek MT8189. It is not a generic ARM64 PC with UEFI. The firmware handoff, FIT contents, board matching, kernel command line, and verified-boot policy are platform-specific.

## Confirmed coreboot and Depthcharge source behavior

Inspected upstream coreboot at commit `dff4740eca3971b120d1b73731d247f72593cb69` and Depthcharge at commit `cc52bfc85e7ec076e70e5a9e07bffecb4a1d28b6`:

- Coreboot places Tarkin in the shared `src/mainboard/google/skywalker` board family. Its Kconfig selects the MT8189 SoC for the family and sets `MAINBOARD_PART_NUMBER="Tarkin"` when `BOARD_GOOGLE_TARKIN` is selected.
- Therefore the base part-name-derived compatible expected from the inspected Depthcharge algorithm is `google,tarkin`. This is a source-derived base string, not yet proof of the runtime board ID/SKU or the final FIT configuration used by the Chromebook.
- Depthcharge's `src/boot/fit.c` parses the FIT `/images` and `/configurations` nodes. A usable configuration must reference both a kernel and an FDT.
- Before ranking configurations, `fit_add_default_compats()` reads coreboot's runtime `cb_mainboard` part string, `board_id` and `sku_id`.
- It builds preferred compatible strings in this order when IDs are defined: `google,<part>-rev<board_id>-sku<sku_id>`, then the revision form, then the SKU form, then the base `google,<part>`. Underscores in the part string are changed to hyphens and the string is lowercased.
- Any platform-specific `fit_add_compat()` strings registered before FIT loading are considered before those defaults.
- Each FIT configuration's `compatible` property is matched against that preference list. The best-ranked match is selected. If there is no compatible match, Depthcharge falls back to the FIT `/configurations/default` entry; if neither exists, loading fails.
- If a configuration has no `compatible` property, this implementation tries to obtain it from the FDT itself, but rejects compressed FDTs and FDT overlays in that legacy case.
- `src/arch/arm/fit.c` then updates the selected tree's `/chosen` and memory information, adds a ramdisk when one was separately supplied in the boot information, applies fixups, flattens the tree and hands it to the ARM Linux boot path.

Relevant upstream source:
- [Coreboot Skywalker/Tarkin Kconfig](https://github.com/coreboot/coreboot/blob/dff4740eca3971b120d1b73731d247f72593cb69/src/mainboard/google/skywalker/Kconfig)
- [Coreboot Skywalker/Tarkin board choices](https://github.com/coreboot/coreboot/blob/dff4740eca3971b120d1b73731d247f72593cb69/src/mainboard/google/skywalker/Kconfig.name)
- [Depthcharge FIT selector](https://github.com/coreboot/depthcharge/blob/cc52bfc85e7ec076e70e5a9e07bffecb4a1d28b6/src/boot/fit.c)
- [Depthcharge ARM FIT handoff](https://github.com/coreboot/depthcharge/blob/cc52bfc85e7ec076e70e5a9e07bffecb4a1d28b6/src/arch/arm/fit.c)
- [FIT API](https://github.com/coreboot/depthcharge/blob/cc52bfc85e7ec076e70e5a9e07bffecb4a1d28b6/src/boot/fit.h)
- [Depthcharge main entry](https://github.com/coreboot/depthcharge/blob/cc52bfc85e7ec076e70e5a9e07bffecb4a1d28b6/src/vboot/main.c)

## Tarkin-specific findings and limits

- Upstream `configs/config.tarkin` is a short configuration fragment enabling the TPS6699X EC, MKBP keymatrix V3.0 and a BOE panel option. It does **not** define a complete FIT boot contract, a FIT load address, or a Tarkin compatible string.
- Upstream `configs/config.skywalker` is also a short hardware-option fragment (MKBP keymatrix V1.0 and TPS6699X EC settings). It does **not** itself establish the FIT contract.
- The base compatible `google,tarkin` follows from coreboot's `MAINBOARD_PART_NUMBER` and Depthcharge's naming algorithm. The actual revision/SKU suffix depends on runtime IDs that have not yet been read from the exact Chromebook.
- The inspected Depthcharge source search did not establish any Tarkin-specific extra `fit_add_compat()` registration.
- The exact FIT `/configurations/default`, compatible strings present in the firmware-expected FIT, kernel/FDT/ramdisk nodes, and memory/load constraints remain unknown.
- The existence of generic FIT parsing code is not proof that the currently active firmware on this specific Chromebook accepts a third-party FIT or an external USB boot path.

## What PRESIDENTOS CI has built

- ARM64 Linux `Image`, Tarkin DTB and modules archive.
- ARM64 initramfs with a conservative removable-USB root discovery path.
- Debian ARM64 + XFCE root filesystem archive.
- A separate 4 GiB ext4 root filesystem image.
- A host-side candidate bundle with provenance and checksums.

All CI outputs are build artifacts. The candidate manifest intentionally says `bootable=false`, `deployable=false`, and `depthcharge_handoff=unverified`.

## Remaining technical blockers

1. **Runtime board IDs:** read the actual board ID and SKU ID for this variant using a safe read-only method to determine whether FIT entries need `-revN` and/or `-skuN` suffixes.
2. **FIT contract:** establish the exact compatible strings, default configuration, kernel/FDT/ramdisk nodes and memory/load constraints from the actual platform build and firmware handoff. Do not guess these values.
3. **Firmware acceptance:** no read-only inventory has established which firmware path and external-boot policy are active on the exact unit.
4. **Kernel command line:** the final command line and handoff contract are unresolved. The initramfs can default to `root=auto-usb`, but no verified firmware-to-kernel path currently supplies or validates the complete boot configuration.
5. **USB hardware support:** enabling generic xHCI/MediaTek xHCI/storage symbols in a kernel config is not proof that the Chromebook's USB controller, PHY, clocks, regulators, interrupts, and Type-C port are described and operational in this DTB.
6. **Whole USB layout:** the ext4 artifact is a root filesystem partition image, not a partitioned USB disk image and not a ChromeOS kernel partition. No disk layout is inferred until the external boot contract is known.
7. **Independent review:** a board-specific boot design and a non-destructive test plan must be reviewed before any device test.

## Safe work that can continue without access to the Chromebook

- Re-run source, kernel, initramfs, rootfs and artifact-integrity tests in CI.
- Add host-side FIT structural tests once the exact firmware-expected FIT metadata is established.
- Validate the ext4 image and initramfs against disposable loopback/test fixtures.
- Keep all artifacts explicitly non-deployable while board matching, firmware acceptance, and USB host support remain unresolved.

## Information needed only for a later hardware-compatibility decision

The exact board revision/SKU and a read-only record of the currently active firmware's supported external-boot path are needed to prove that the correct Tarkin variant and boot route have been selected. Do not send passwords, serial numbers, or other personal identifiers.

## Safety boundary

Routine development and CI must not write Chromebook firmware or internal storage. Firmware replacement, verified-boot bypass, and bootloader flashing are outside this work. No physical-device test is authorized by a successful CI build.
