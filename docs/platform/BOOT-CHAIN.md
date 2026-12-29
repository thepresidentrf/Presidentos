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

## Update — CM1406 runtime identifiers confirmed

A read-only observation from this unit recorded:

- board-id: `00 00 00 03` (integer `3`)
- sku-id: `00 00 10 05` (integer `4101`)

The compatible candidate priority derived from the inspected Depthcharge selector is therefore:

1. `google,tarkin-rev3-sku4101`
2. `google,tarkin-rev3`
3. `google,tarkin-sku4101`
4. `google,tarkin`

The project helper and unit test cover the candidate-string generation. This closes the missing-ID observation for this particular device, but **does not** establish which compatible strings are present in its active firmware FIT, what its default configuration is, or whether external USB boot is accepted.

## Tarkin-specific findings and limits

- Upstream `configs/config.tarkin` is a short configuration fragment enabling the TPS6699X EC, MKBP keymatrix V3.0 and a BOE panel option. It does **not** define a complete FIT boot contract, a FIT load address, or a Tarkin compatible string.
- Upstream `configs/config.skywalker` is also a short hardware-option fragment (MKBP keymatrix V1.0 and TPS6699X EC settings). It does **not** itself establish the FIT contract.
- The base compatible `google,tarkin` follows from coreboot's `MAINBOARD_PART_NUMBER` and Depthcharge's naming algorithm. The runtime IDs have since been observed on this CM1406: board-id 3 and sku-id 4101. The corresponding preferred candidates are `google,tarkin-rev3-sku4101`, `google,tarkin-rev3`, `google,tarkin-sku4101`, then `google,tarkin`; the active firmware FIT still needs inspection.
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

1. **Runtime board IDs — observed:** this CM1406 reports board-id `3` and sku-id `4101` from the live Coreboot device tree. This narrows the candidate compatible priority to `google,tarkin-rev3-sku4101`, `google,tarkin-rev3`, `google,tarkin-sku4101`, and `google,tarkin`. These are selection candidates only; they do not prove the active firmware FIT contains a matching configuration.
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


## Update: MT8189 USB enablement work found (2026-12-20)

A Linux v3 patch series posted 2026-12-10 adds MT8189-specific MTU3/xHCI support, including wakeup handling. It describes five MT8189 USB controllers; only controller 0 is behind MTU3. The author reports testing on Genio 720-EVK (MT8391) and 520-EVK (MT8371), not on the Tarkin Chromebook. The public thread contains review acknowledgements for binding fixes but does not prove that the full series is merged or that Tarkin's exact USB port topology is enabled.

- [MT8189 USB v3 patch series](https://lore.kernel.org/linux-mediatek/20261210-mt8189-add-usb-support-v3-0-c013073fe561@collabora.com/)
- [Tarkin board DTS series](https://lore.kernel.org/linux-mediatek/20261211133756.18950-2-sinha.aryan03@gmail.com/)

This is a concrete path for the USB blocker, not a finished solution. PRESIDENTOS must check the kernel base and prerequisites, integrate a coherent patch set, and verify Tarkin's USB controller/PHY/clock/regulator/port descriptions before any USB-boot claim.

## Read-only chain audit — 2026-12-20

The repository was re-audited against the actual boot scripts and current build workflow.

| Link | Audit result | Evidence / remaining condition |
|---|---|---|
| Chromebook firmware → external boot | **Unverified** | The current device's accepted external-boot route and policy are not established by repository sources. |
| Firmware → Depthcharge FIT selection | **Source algorithm understood; runtime IDs observed; target contract missing** | This CM1406 reports board-id 3 / SKU 4101, so candidate compatibles are known. The active firmware FIT contents, default configuration, kernel/FDT/ramdisk references, and acceptance policy remain unverified. |
| Depthcharge → Linux kernel | **Compile-only** | CI builds a Depthcharge ARM64 ELF for compile validation, not a firmware payload or a tested handoff. |
| Kernel → Tarkin DTB | **Built; board peripherals incomplete** | The DTB target compiles, but the submitted Tarkin board baseline explicitly omits Chromebook USB-controller enablement. |
| Kernel → USB mass storage | **Not established** | Built-in xHCI/storage Kconfig symbols are present, but the board DTS does not yet describe a proven USB controller/PHY/port path for CM1406. |
| Initramfs → USB root | **Host logic tightened; hardware discovery untested** | Initramfs now rejects explicit `root=/dev/...` arguments and only scans partitions on devices whose sysfs `removable` flag is `1`. It checks the PRESIDENTIOS marker and `/sbin/init` before switching root. |
| USB root → Debian/XFCE | **Rootfs built; runtime untested** | The ext4 root partition and XFCE rootfs build in CI, but no real boot or desktop session has been observed. |

### Corrective change made during this audit

The earlier initramfs accepted an explicit `/dev/...` root argument. That could have allowed an unverified command line to select internal storage, even though automatic discovery was USB-only. This path has been removed: only `root=auto-usb` (or the legacy alias `root=USB`) is accepted. A regression test now checks that explicit root devices are rejected.

This is a source-level safety improvement, not evidence that a physical USB device is detected. Some USB sticks report `removable=0`; those will fail closed and will not be selected.

### Current verdict

**The boot chain is NOT validated end to end and PRESIDENTIOS is NOT ready to boot on the CM1406.** The current repository proves component builds and host-side checks only. The decisive blockers remain the exact firmware/Depthcharge handoff and a Tarkin-specific USB host-controller device-tree implementation validated against the actual board. No complete USB disk image exists.

No firmware, Chromebook internal storage, or USB device was written as part of this audit. Do not raw-write the host-side candidate or the standalone ext4 root-partition artifact.

## Update — CI workflow #320 (2026-12-20)

The current integration workflow completed all six jobs successfully on commit `4bc023ff1ad9764264a8f11559e11e98a751fd36`:
https://github.com/thepresidentrf/Presidentos/actions/runs/50634918332

The kernel integration script now fetches and applies the recorded dependency queue, including the MT8189 USB v3 series, Genio MT8189 v4 foundation and Tarkin/Skywalker v2 board series, before compiling the ARM64 Image, modules and `mt8189-skywalker-tarkin.dtb`. This is stronger source/build evidence than the earlier baseline, but the DTS audit still checks source presence and include consistency; it does not prove that the CM1406's external USB receptacle is correctly routed or usable as a host port.

The four readiness gates remain:
- Firmware acceptance of an external boot route: unverified on the target.
- FIT/Depthcharge handoff: source selection algorithm traced, exact runtime IDs/configuration/load contract unresolved.
- USB host-controller path: SoC dependency patches compile, but Tarkin connector/PHY/clock/regulator/interrupt routing is not hardware-validated.
- Whole-disk USB layout: deliberately not generated until the preceding boot contract is known.

The successful host-side candidate remains explicitly `BOOTABLE=NO`, `DEPLOYABLE=NO`, `FLASHABLE=NO`. Its ext4 root partition is not a disk image. Do not write it to the Chromebook or treat it as a bootable USB.


## Pinned bootloader contract audit — 2026-12-21

The Phase 4 build script pins the exact upstream inputs used for its compile-validation build:

- Coreboot: `42bf1935ff55dd10da1d54091489e923b07c971c`
- Depthcharge: `092fd201fa49e5e1dd52afd9b58c574889ef77b1`
- Chrome EC headers: `6176b02273789f262bcc32dfe5a30b1dad2b9451`
- vboot_reference: `7fc655b82135d4c92f0d0fcacec3d956a7fe8cae`

The exact pinned sources were inspected rather than relying on the older revisions cited above.

### What the pinned Skywalker/Tarkin configuration establishes

Depthcharge's `configs/config.baseboard.skywalker` enables FIT and supplies these compile-time memory-layout settings:

| Symbol | Value | Meaning in this Depthcharge configuration |
|---|---:|---|
| `CONFIG_BASE_ADDRESS` | `0xF1000000` | Depthcharge base address used by the ARM64 memory exclusion logic |
| `CONFIG_KERNEL_START` | `0xD0000000` | Kernel-start boundary used by the same logic |
| `CONFIG_KERNEL_FDT_ADDR` | `0xF0000000` | FDT address boundary used by the same logic |
| `CONFIG_KERNEL_FIT` | `y` | Enables FIT kernel handling |

The Tarkin fragment adds the TPS6699X EC, MKBP keymatrix V3.0 and BOE panel selection. It does not override those four baseboard settings. The PRESIDENTOS Phase 4 script merges the pinned `config.baseboard.skywalker` and `config.tarkin` fragments before Kconfig resolution.

These are values in the pinned Depthcharge source configuration. They are **not** evidence that the active firmware on the user's Chromebook was built from these exact sources, nor do they identify the contents or acceptance policy of its firmware FIT.

### Exact FIT selection behavior in the pinned Depthcharge source

The pinned `src/boot/fit.c` confirms the following:

1. Depthcharge reads the FIT `/images` and `/configurations` nodes.
2. A candidate configuration is skipped unless it references both a kernel image and an FDT image. A ramdisk reference is optional.
3. The configuration's `compatible` property is ranked against the platform preference list. The best-ranked match is selected.
4. If there is no compatible match, the named `/configurations/default` configuration is used if it is valid. If neither a match nor a valid default exists, FIT loading fails.
5. For a legacy configuration without its own `compatible` property, Depthcharge attempts to read it from the FDT. That fallback rejects compressed FDTs and FDT overlays.
6. The base compatible is derived from coreboot's runtime mainboard part string. For the pinned Tarkin board choice, coreboot sets the part number to `Tarkin`, so the base string is `google,tarkin`. Depthcharge additionally tries revision/SKU-specific forms when those runtime IDs are defined, in this order: part+revision+SKU, part+revision, part+SKU, then the base part string.

The exact board revision/SKU values are still unavailable from source alone. Therefore PRESIDENTOS must not manufacture a revision/SKU compatible string.

### ARM64 kernel placement: an important correction to the load-address question

In the pinned `src/arch/arm/boot64.c`, the ARM64 handoff does not simply jump to a fixed FIT `load` address. It reads the Linux ARM64 Image header, uses `text_offset` and `image_size`, finds a suitable free physical-memory range, subtracts reserved memory and the configured low-memory exclusion region, and selects a 2 MiB-aligned placement (with physical KASLR unless configured otherwise). The selected kernel is decompressed/copied there before the handoff.

The FIT image parser in the pinned `src/boot/fit.c` records the image data and compression method; it does not read a FIT image-node `load` property into its image structure. Consequently, a guessed FIT `load` property is not a substitute for understanding this ARM64 placement algorithm.

The selected FDT is separately updated with `/chosen`, memory and ramdisk information, then flattened and passed to the ARM64 Linux handoff. This confirms source-level behavior, not a hardware-tested handoff.

Pinned source links:
- [Depthcharge FIT parser](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/src/boot/fit.c)
- [Depthcharge ARM64 placement and handoff](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/src/arch/arm/boot64.c)
- [Depthcharge Skywalker base configuration](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/configs/config.baseboard.skywalker)
- [Depthcharge Tarkin configuration](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/configs/config.tarkin)
- [Coreboot Skywalker/Tarkin Kconfig](https://github.com/coreboot/coreboot/blob/42bf1935ff55dd10da1d54091489e923b07c971c/src/mainboard/google/skywalker/Kconfig)
- [Coreboot Skywalker/Tarkin board choices](https://github.com/coreboot/coreboot/blob/42bf1935ff55dd10da1d54091489e923b07c971c/src/mainboard/google/skywalker/Kconfig.name)

### What this resolves — and what it does not

**Resolved from pinned source:** FIT is enabled in the Skywalker baseboard config; the Tarkin fragment inherits the three memory-layout values; the base Tarkin compatible and compatible-ranking algorithm are known; the ARM64 kernel placement algorithm is known.

**Still unresolved:** actual runtime board ID/SKU; actual firmware FIT contents and default configuration; whether this Chromebook's active firmware accepts the candidate format or external USB boot; exact firmware-to-kernel command line; and hardware validation of the Tarkin USB host-controller/PHY/port path.

This narrows the source-level investigation but does not change the release decision: no bootable USB disk image is justified yet. No firmware or Chromebook internal storage was changed.


## Read-only CM1406 firmware metadata and pinned FIT parser audit — 2026-12-29

A further read-only observation from the target's live device tree records:

- `/firmware/coreboot/compatible`: `coreboot`.
- `/firmware/chromeos/compatible`: `chromeos-firmware`.
- `/firmware/chromeos/firmware-type`: `developer`.
- `fw-config` bytes: `00 00 00 00 96 00 01 02` (raw value only; no authoritative schema was used to decode it).
- The previously observed board-id 3 and SKU 4101 are reproduced by this observation.

These are runtime device-tree metadata. In particular, `firmware-type=developer` does not by itself prove that this firmware accepts a third-party FIT or that an external USB boot path is enabled. The live device tree does not expose the active firmware FIT's configuration table.

### Additional details confirmed in the exact pinned Depthcharge FIT parser

The parser at pinned commit `092fd201fa49e5e1dd52afd9b58c574889ef77b1` was read directly:

- FIT image nodes are consumed through their `data` and `compression` properties. The parser recognizes `none`, `lzma`, and `lz4` for ordinary image decompression; unsupported compression values are rejected when decompression is attempted.
- Configuration nodes are associated through `kernel`, `fdt`, optional `ramdisk`, and optional `compatible` properties. Both kernel and FDT references are mandatory for a boot candidate.
- If a configuration has no `compatible` property, the legacy fallback reads it from the FDT itself. That fallback rejects a compressed FDT and rejects overlays when no configuration-level compatible is supplied.
- A referenced ramdisk must use `compression = "none"`; this code path explicitly rejects compressed ramdisks.
- A compatible-ranked configuration wins over the default. The named default is used only when there is no compatible-ranked candidate; without either, loading fails.
- The ARM64 handoff reads the Linux Image header, uses `text_offset` and `image_size`, chooses a 2 MiB-aligned available memory slot after subtracting reserved ranges and the configured low-memory exclusion region, then relocates/decompresses the kernel. A guessed FIT `load` address is not a substitute for this algorithm.

Pinned source files:
- [FIT parser](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/src/boot/fit.c)
- [ARM64 placement and handoff](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/src/arch/arm/boot64.c)
- [Skywalker baseboard configuration](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/configs/config.baseboard.skywalker)
- [Tarkin configuration fragment](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/configs/config.tarkin)

### Consequence for PRESIDENTOS

This audit is sufficient to specify several parser-level structural requirements for a future FIT fixture, but not to define a deployable FIT. The active firmware's accepted boot source, trusted FIT/signature policy, exact configuration/default contract, and real-device kernel handoff remain unverified. No FIT image or USB disk image is being labelled bootable on the basis of this source audit.


## Depthcharge USB boot-path source audit — 2026-12-29

The pinned Skywalker Depthcharge source contains a concrete USB mass-storage path in addition to the FIT parser:

- `src/board/skywalker/board.c` defines `USB_PORT3_BASE_ADDRESS=0x11260000` and `board_setup()` calls `setup_usb_host(USB_PORT3_BASE_ADDRESS)`. This registers an xHCI host controller for port 3. Port 0 is added only when `CONFIG(BOARD_USE_USB_PORT0)` is enabled.
- The board's USB initialization callback asserts the GPIO named `XHCI init done` to notify the EC to enable USB VBUS, then waits 500 ms. This is board-specific power sequencing, not merely a generic xHCI Kconfig selection.
- `src/drivers/storage/usb.c` connects libpayload USB mass-storage devices to Depthcharge's removable block-device list. Its read path uses USB MSC block reads and its registration function adds a removable storage controller.
- Coreboot libpayload's pinned `drivers/usb/Kconfig` defines `USB_MSC` as USB mass-storage support, defaulting to enabled when USB is enabled unless overridden.
- The PRESIDENTOS libpayload defconfig's `CONFIG_LP_STORAGE=n` disables the generic libpayload storage-device option (e.g. ATA/NVMe support); it must not be interpreted on its own as proof that USB MSC is disabled. The actual resolved `.config` and linked symbols still need checking in the Phase 3/4 artifact.

Pinned source references:
- [Skywalker board USB setup](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/src/board/skywalker/board.c)
- [Depthcharge USB block-device bridge](https://github.com/coreboot/depthcharge/blob/092fd201fa49e5e1dd52afd9b58c574889ef77b1/src/drivers/storage/usb.c)
- [Coreboot libpayload USB Kconfig](https://github.com/coreboot/coreboot/blob/42bf1935ff55dd10da1d54091489e923b07c971c/payloads/libpayload/drivers/usb/Kconfig)

### Consequence

This establishes that the pinned upstream Skywalker/Tarkin Depthcharge source is designed to initialize xHCI port 3 and expose USB mass-storage devices to its removable block-device layer. It is a much stronger source-level match to the observed CM1406 port-3 path than a generic USB Kconfig setting. It does **not** prove the installed Chromebook firmware enables USB boot, accepts a third-party FIT, or that the exact compiled PRESIDENTIOS Depthcharge artifact contains all required USB MSC code and board sequencing. The latter must be checked in the generated Phase 3/4 configuration and link map before any FIT packaging claim.
