# PRESIDENTOS Phase 5 — ARM64 integration bundle

## Goal

Phase 5 assembles independently built PRESIDENTOS components into one traceable host-side bundle. It does not create a Chromebook boot image.

## Inputs

- A validated PRESIDENTOS ARM64 root filesystem.
- An ARM64 Linux Image, Tarkin MT8189 DTB, modules archive and build report.
- The Phase 4 Depthcharge ARM64 compile-validation ELF and build status.

## Bundle layout

- rootfs/rootfs-arm64.tar.gz
- kernel/Image
- kernel/mt8189-skywalker-tarkin.dtb
- kernel/modules-root.tar.gz
- kernel/BUILD-REPORT.txt
- depthcharge/depthcharge-compile-validation.elf
- depthcharge/BUILD-STATUS.txt
- depthcharge/static_fw_config.generated.h
- PHASE5-STATUS.txt
- SHA256SUMS

## Depthcharge configuration clarification

Phase 4 no longer uses the old synthetic all-false static_fw_config.h placeholder. Its CI build compiles Coreboot's pinned sconfig generator and runs it against the upstream Skywalker mainboard devicetree to generate the header used for Depthcharge compile validation.

That generated header is **not** a complete Coreboot firmware configuration, firmware image, verified-boot configuration, or deployable Depthcharge payload. Phase 4 produces an ARM64 ELF for compile/link validation only.

## Explicit limitations

**The Phase 5 bundle is not bootable, not installable and must not be flashed.** It does not include a complete Coreboot firmware image or a validated Chromebook boot handoff. The USB root-device identifier and kernel command line are unresolved. The active firmware/verified-boot contract and physical hardware compatibility have not been established.

## Remaining engineering gates

1. Define and document the supported, board-specific firmware-to-Depthcharge handoff without changing device firmware.
2. Establish the exact kernel entry contract, DTB selection and command-line ownership.
3. Design USB root-device discovery and initramfs handoff, then test these components in a host-side emulator/test harness.
4. Verify kernel modules, rootfs layout and required platform drivers against the selected boot contract.
5. Have the complete boot design independently reviewed before any physical-device test is considered.

No claim of Chromebook boot success is made by this phase.
