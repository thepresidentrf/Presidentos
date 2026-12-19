# USB boot readiness — Tarkin

## Current decision: NOT READY

The Phase 7 archive is a host-side integration bundle, not a USB boot image. Do not raw-write it to a USB drive and do not treat renaming or repackaging the archive as making it bootable.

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
5. **USB root discovery:** choose a stable root-device discovery mechanism and implement timeout/error handling in the initramfs. The current Phase 7 manifest leaves root_device and kernel_command_line null.
6. **Driver and device-tree validation:** verify storage-controller, USB host, regulator, clock, interrupt and console dependencies against the exact Tarkin device tree and kernel configuration.
7. **Host-side integration test:** exercise the selected handoff metadata, initramfs startup and root-device discovery in a disposable emulator/test harness before considering any physical-device test.
8. **Independent review:** review the complete board-specific boot design and recovery implications before any device interaction.

## Safety boundary

Routine development and CI must not write Chromebook firmware or internal storage. Firmware replacement, verified-boot bypass and bootloader flashing are outside this readiness work. A physical-device test is out of scope until the boot contract is complete and independently reviewed.

## Phase 7 artifact

The Phase 7 artifact is named presidentos-phase7-arm64-host-integration. Its manifest intentionally records bootable=false, deployable=false, an unresolved root device, an unresolved kernel command line and an unverified verified-boot contract.
