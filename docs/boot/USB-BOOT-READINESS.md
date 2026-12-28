# USB boot readiness — Tarkin

## Current decision: NOT READY

The latest CI run builds the host-side components successfully, but its USB candidate is explicitly **not bootable** and **not deployable**. Do not raw-write the candidate archive or the ext4 root-partition artifact to a USB drive expecting it to boot.

## Latest verified CI results (2026-12-20)

Workflow run #313 completed successfully on branch `dev/rebuild-from-zero`, commit `84122d78a7cc205d88e6ab03ab4856850417121d`.

Workflow: https://github.com/thepresidentrf/Presidentos/actions/runs/50607583596

All six jobs completed successfully:

- Tarkin ARM64 kernel integration: Linux `Image`, Tarkin DTB and modules built.
- Repository and Python checks: foundation, shell/Python syntax and unit tests passed.
- Debian ARM64 minimal root filesystem: built and validated.
- Debian ARM64 + XFCE root filesystem: built and validated; 4 GiB ext4 root partition image created and checked.
- Standalone ARM64 initramfs: built.
- Host-side USB candidate: assembled and verified.

Published artifacts include the kernel, initramfs, Debian rootfs archive, XFCE ext4 root-partition image, and `presidentos-usb-candidate-not-bootable`. The candidate artifact SHA-256 is `b05144fac54618b9cb454ec411a6415ea3502d39b18afaebd7c26da37f7ce376`; the kernel artifact SHA-256 is `354384ed39a6f96747d2c2de1eb43c99c2f5667aad7e8c120b7c34414ab89eb4`.

The ext4 artifact is a **root partition image only**. It is not a partitioned USB disk image, a ChromeOS kernel partition, or a bootable image. The candidate manifest intentionally keeps `bootable=false`, `deployable=false`, FIT metadata unresolved, and the Depthcharge handoff unverified.

## USB root initramfs behavior

The initramfs supports `root=auto-usb` (also its default when no root argument is supplied):

- It scans only block devices whose sysfs `removable` attribute is `1`; it never falls back to internal eMMC.
- It inspects partitions, tries ext4, and accepts only a filesystem containing `/etc/presidentos-release` and an executable `/sbin/init`.
- It performs identity checks read-only before switching to the selected root.
- It waits up to 60 seconds for USB storage.
- The kernel config requires built-in USB host/storage, SCSI disk, ext4, devtmpfs, procfs, sysfs and initramfs symbols.

This is host-build and script-test coverage, not physical USB-controller validation. Some USB storage devices report `removable=0` and will intentionally not be auto-selected.

## Tarkin-specific boot blockers

1. **FIT and board matching:** Linux Chromebook boot-flow documentation describes Depthcharge FIT images and DTB selection using board name, revision and SKU. The Skywalker Depthcharge defconfig enables FIT, but Tarkin is a variant of the Skywalker board family. The exact runtime match list and FIT configuration for this device's revision/SKU are not verified.
2. **Firmware handoff and acceptance:** no read-only inventory proves which external-boot path or verified-boot policy the exact Chromebook currently accepts. A Depthcharge compile-validation ELF is not a firmware payload.
3. **USB controller device-tree support:** the initial submitted Tarkin/Skywalker Linux board series explicitly leaves USB controller enablement out. Built-in Kconfig symbols alone do not provide the board-specific USB PHY, clocks, regulators, interrupts, port routing or a working host controller.
4. **Kernel command line:** final firmware-to-kernel arguments and the root-device handoff are unresolved.
5. **Whole USB layout:** no partitioned disk image is produced because the correct boot partition format and handoff are not yet established.

## Work that can safely continue in CI

- Static source/configuration audits and regression tests.
- Ext4 filesystem integrity and identity tests using disposable host-side fixtures.
- Initramfs discovery tests using disposable removable-device fixtures.
- FIT structural validation after exact board/revision/SKU matching metadata is sourced and independently checked.
- Keep all generated bundles marked `bootable=false` and `deployable=false`.

## Hardware information gate

No Chromebook information is needed for the source and CI checks above. Before any claim of compatibility with the actual unit, its exact model/board revision/SKU and a read-only description of the currently supported external-boot path are required. Do not provide passwords, serial numbers, or personal identifiers.

## Safety boundary

Do not write to internal storage or alter firmware as part of routine development. Firmware replacement, verified-boot bypass and bootloader flashing are outside the project workflow. A physical-device test is out of scope until the boot contract is complete and independently reviewed.

## New upstream MT8189 USB work (checked 2026-12-20)

A v3 Linux patch series dated 2026-12-10 adds MT8189 support around the MTU3 and MediaTek xHCI wakeup paths. It documents five USB controllers on MT8189 and says only controller 0 is behind MTU3. The series was tested on Genio 720-EVK (MT8391) and 520-EVK (MT8371), not on Tarkin/CM1406. The public thread shows review acknowledgements on two binding fixes, but does not establish that the full series is merged or that the Tarkin board DTS enables the correct USB ports.

References:
- https://lore.kernel.org/linux-mediatek/20261210-mt8189-add-usb-support-v3-0-c013073fe561@collabora.com/
- https://lore.kernel.org/linux-mediatek/20261211133756.18950-2-sinha.aryan03@gmail.com/

Action: compare the current PRESIDENTOS kernel base against the patch series and its prerequisites; integrate only a compatible, reviewable set; then audit the Tarkin DTS port routing, PHYs, clocks, regulators and Type-C mapping. Do not treat this patch series alone as proof that USB boot works on CM1406.

## Latest validation — workflow #320 (2026-12-20)

Workflow: https://github.com/thepresidentrf/Presidentos/actions/runs/50634918332  
Commit: `4bc023ff1ad9764264a8f11559e11e98a751fd36`

All six CI jobs completed successfully: repository/Python checks, minimal rootfs, XFCE rootfs, initramfs, Tarkin ARM64 kernel integration, and host-side candidate assembly. The kernel integration script applies the pinned MT8189 dependency queue, including MT8189 USB v3, Genio v4 and Tarkin/Skywalker v2 series, then builds the ARM64 Image and Tarkin DTB. This establishes that the selected patch queue applies and compiles in CI; it does not establish that the Chromebook's physical USB ports are enabled or operational.

Artifacts:
- Candidate bundle: `presidentos-usb-candidate-not-bootable` (555,426,736 bytes; archive digest `b897c343a8c1247247b77322ac603a0f276ea6e2fdae1a09fb535b6eabbadff1`).
- Kernel bundle: `presidentos-tarkin-kernel-arm64` (116,496,195 bytes).
- XFCE ext4 root partition: separate artifact; not a whole-disk image.

## Four requested gates — current disposition

1. **Firmware/external-boot acceptance — BLOCKED on target evidence.** CI cannot inspect which external-boot route the exact CM1406 firmware accepts. No firmware changes or verified-boot bypass are part of this project.
2. **FIT / Depthcharge handoff — BLOCKED on exact contract.** The source-level FIT selection algorithm is documented, but runtime board revision/SKU, expected compatible strings, default configuration, load constraints and kernel command line are not established. Do not invent these values or package a guessed FIT.
3. **Tarkin USB controller and port path — PARTIALLY ADVANCED.** The dependency queue now fetches/applies MT8189 USB v3 and its Genio/Tarkin prerequisite series, and the resulting kernel/DTB compile. The initial Tarkin board DTS still does not prove Chromebook USB host-controller, PHY, clock, regulator, interrupt and connector routing. A compile is not a port test.
4. **Whole USB disk image — INTENTIONALLY GATED.** No partition layout or firmware boot partition format can be selected until gates 1–3 define the real handoff. The current ext4 file is only a Linux root partition. A whole-disk image made now would be speculative and must not be presented as bootable.

**Decision remains NOT READY / NOT BOOTABLE.** No artifact from workflow #320 should be raw-written to a USB stick as a boot image. The Chromebook's internal storage and firmware remain untouched.

## Updated evidence — 2026-12-25

Latest successful integrated build observed for this branch:

- Workflow run #349: https://github.com/thepresidentrf/Presidentos/actions/runs/51448376812
- Source commit: `c3bc37c74cbff0ee18415668c594d30b1388cf8e`
- All six jobs completed successfully: Tarkin kernel/DTB, repository checks, minimal rootfs, XFCE rootfs, initramfs, and host-side candidate assembly.
- A later duplicate push run #350 (ID `51617360935`) was cancelled before checkout; it did not supersede the successful run #349.

### Tarkin USB port-3 DTB audit

The kernel job's audit of the compiled DTB reports:

- Six USB controller nodes found; exactly one enabled.
- One USB PHY parent enabled: `/soc/t-phy@11b00000`.
- `CM1406_PORT3_LIVE_TREE_MATCH=YES`.
- Compiled XHCI PHY cells `[43, 3, 44, 4]` exactly match the expected live-tree values.
- Verdict: `CM1406_PORT3_DTB_MATCHES_LIVE_TREE_RUNTIME_TEST_REQUIRED`.

This is a meaningful static device-tree match for the observed CM1406 port-3 path. It is not proof of Linux runtime enumeration, VBUS/power behavior, interrupts, Type-C routing, or successful USB boot.

### Latest read-only SanDisk observation

On the CM1406 under ChromeOS, the SanDisk Cruzer was reconnected and observed as USB ID `0781:5530`, block device `/dev/sdb`, capacity 14.9 GiB, USB transport, and `RM=1` / sysfs `removable=1`. The supplied `lsblk -f` and `/proc/partitions` output showed no child partition such as `/dev/sdb1`; ChromeOS displayed the whole device mounted at `/media/removable/UNTITLED`. The filesystem/partition layout is therefore still not established. This confirms ChromeOS sees the stick as removable, but does not test the PRESIDENTOS kernel.

### Current gate status

- **Initramfs source logic:** present and covered by static unit checks; actual device discovery and switch-root have not been exercised on the Chromebook.
- **USB removable-device prerequisite:** confirmed for this SanDisk under ChromeOS (`removable=1`).
- **Compiled Tarkin port-3 DTB:** exact static live-tree match; runtime test still required.
- **FIT/Depthcharge, firmware acceptance, command line, and whole-disk layout:** unresolved.
- **Overall decision:** remains **NOT READY / NOT BOOTABLE / NOT DEPLOYABLE**. Do not write the candidate or the standalone ext4 root-partition artifact to the USB stick as a boot image.



## Latest validation — workflow #363 (2026-12-26)

Workflow: https://github.com/thepresidentrf/Presidentos/actions/runs/51940484286  
Commit: `cd3ac84264b56b079fad594e572ca9026570b49d`

All six jobs completed successfully:

- Repository and Python checks, including the new behavioral USB-root discovery tests.
- MT8189 patch integration and Tarkin ARM64 kernel/DTB compilation.
- Debian ARM64 minimal and XFCE root filesystems.
- Standalone ARM64 initramfs build.
- Host-side USB candidate assembly and verification.

Published candidate artifact:
- `presidentos-usb-candidate-not-bootable`
- 555,436,021 bytes; artifact SHA-256: `fbf71720a23cb3673d0222a0d6e01cb2519ecf94076c23908e530670837158f5`.

The initramfs root-discovery code is now a shared helper packaged at `/lib/usb-root-discovery.sh`. Host-side behavioral fixtures verify acceptance of a marked PRESIDENTOS partition on a removable disk, rejection of non-removable disks, rejection of a disk without a partition node, and rejection of a partition missing the PRESIDENTOS identity markers. These tests run against host fixtures; they do not mount or write the Chromebook's SanDisk and do not simulate the real Linux USB controller.

The helper deliberately scans partition nodes only. The CM1406 SanDisk observation showed no child partition in the supplied `lsblk`/`/proc/partitions` output, so that observation does not demonstrate a layout that this initramfs can boot from. The final USB disk layout remains intentionally undecided.

**Readiness decision remains NOT READY / NOT BOOTABLE / NOT DEPLOYABLE.** Workflow #363 validates source, builds and host-side tests only. It does not resolve the actual firmware FIT, external-boot acceptance, Depthcharge handoff, final kernel command line, or physical USB runtime behavior. Do not write the candidate archive or ext4 root-partition artifact to the SanDisk as a boot image.
