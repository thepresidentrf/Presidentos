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
