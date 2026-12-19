# USB boot readiness — Tarkin

## Current decision: NOT READY

The Phase 7 archive is a host-side integration bundle, not a USB boot image. Do not raw-write it to a USB drive and do not treat renaming or repackaging the archive as making it bootable.

## Recent USB-root implementation

The initramfs now supports `root=auto-usb` (also the default when no root argument is supplied):

- It scans only block devices whose sysfs `removable` attribute is `1`; it does not fall back to internal eMMC.
- It inspects partitions, tries the configured filesystem type (default `ext4`), and accepts only a filesystem containing both `/etc/presidentos-release` and an executable `/sbin/init`.
- It mounts the accepted root read-only for identity checks, then remounts it read-write for the final handoff.
- It waits up to 60 seconds for USB storage to appear.
- The initramfs builder now links the BusyBox `mkdir` and `umount` applets required by this path.

The kernel fragment now requests built-in (not modular) support for xHCI, MediaTek xHCI, USB mass storage/UAS, SCSI disk, ext4, devtmpfs, procfs, sysfs and initramfs. The kernel build script rejects configurations where any required symbol is not `=y`.

This is a safer first USB-root implementation, not proof that the Tarkin USB controller, port power, PHY, or removable-media reporting work on the physical Chromebook. Some USB storage devices may report `removable=0`; those will intentionally not be auto-selected by this conservative first pass.

## Important remaining storage-format gap

The current root filesystem artifact is a compressed tar archive, not an ext4 partition image. The initramfs expects an already prepared ext4 partition containing the extracted PRESIDENTOS root filesystem. No partitioned USB disk image or bootable image has been generated.

## Confirmed host-side components

- ARM64 Linux kernel Image was compiled.
- Tarkin MT8189 device-tree blob was compiled.
- ARM64 kernel modules archive was generated.
- ARM64 initramfs was generated and its CPIO structure was validated.
- Debian ARM64 root filesystem archive was generated.
- Phase 7 verifies archive integrity, source provenance and SHA-256 inventory.

## Blocking boot-contract questions

1. **Firmware handoff:** identify the supported, documented handoff provided by the Chromebook's existing firmware for this exact board/SKU. A Depthcharge compile-validation ELF is not a firmware payload.
2. **Depthcharge payload contract:** determine the exact payload format, entry point, load address, required metadata and compatibility constraints from authoritative upstream board sources. Do not infer these from a successful ELF link.
3. **FIT / kernel metadata:** define and validate the expected kernel/DTB packaging and metadata, if required by the selected handoff.
4. **Kernel command line:** specify console, memory, initramfs and root-device arguments based on verified board facts.
5. **USB root image:** create and validate an ext4 root partition image from the rootfs archive, with a reproducible layout and filesystem identity.
6. **Driver and device-tree validation:** verify storage-controller, USB host, regulator, clock, interrupt and console dependencies against the exact Tarkin device tree and kernel configuration.
7. **Host-side integration test:** exercise initramfs discovery against disposable removable-media fixtures and validate the selected handoff metadata in a test harness before considering any physical-device test.
8. **Independent review:** review the complete board-specific boot design and recovery implications before any device interaction.

## Safety boundary

Routine development and CI must not write Chromebook firmware or internal storage. Firmware replacement, verified-boot bypass and bootloader flashing are outside this readiness work. A physical-device test is out of scope until the boot contract is complete and independently reviewed.

## Phase 7 artifact

The Phase 7 artifact is named presidentos-phase7-arm64-host-integration. Its manifest intentionally records bootable=false, deployable=false, an unresolved root device, an unresolved kernel command line and an unverified verified-boot contract.
