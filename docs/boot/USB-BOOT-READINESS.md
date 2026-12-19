# USB boot readiness — Tarkin

## Current decision: NOT READY

The latest CI run builds all required host-side components, but its USB candidate is explicitly **not bootable**. Do not raw-write the candidate archive or the ext4 root-partition artifact to a USB drive expecting it to boot.

## Confirmed CI results

The workflow run on commit `1940df9121fe9b827bdb9eabf3631910b4a36eb9` completed successfully:

- Tarkin ARM64 kernel `Image`, DTB and modules archive compiled.
- ARM64 initramfs built.
- Debian ARM64 + XFCE root filesystem built.
- A 4 GiB ext4 root filesystem partition image created and checked.
- Host-side USB candidate bundle assembled with provenance and checksums.

Workflow: https://github.com/thepresidentrf/Presidentos/actions/runs/50526613654

The ext4 artifact is a **root partition image only**. It is not a partitioned USB disk image, a ChromeOS kernel partition, or a bootable image.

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

Do not write to internal storage or alter firmware as part of routine development. Firmware replacement, verified-boot bypass and bootloader flashing are outside this project workflow. A physical-device test is out of scope until the boot contract is complete and independently reviewed.
