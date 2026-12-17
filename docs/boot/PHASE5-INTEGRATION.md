# PRESIDENTOS Phase 5 — ARM64 integration bundle

## Goal

Phase 5 assembles the independently built PRESIDENTOS components into one
traceable integration bundle. It does not create a flashable Chromebook image.

## Inputs

- A completed PRESIDENTOS ARM64 root filesystem from `scripts/build-rootfs.sh`.
- A kernel build directory containing ARM64 `Image`, the Tarkin MT8189 DTB,
  `modules-root.tar.gz`, and `BUILD-REPORT.txt`.
- The Phase 4 Depthcharge output containing
  `depthcharge-compile-validation.elf` and `BUILD-STATUS.txt`.

Run:

```sh
bash scripts/assemble-phase5.sh ROOTFS_DIR KERNEL_BUILD_DIR DEPTHCHARGE_OUTPUT_DIR OUTPUT_DIR
```

The output directory must not already exist. The script validates required
files and metadata, copies inputs into a clean staging directory, creates a
rootfs archive, and generates a SHA-256 manifest. It never writes to a block
device, firmware region, or Chromebook internal storage.

## Bundle layout

- `rootfs/rootfs-arm64.tar.gz`
- `kernel/Image`
- `kernel/mt8189-skywalker-tarkin.dtb`
- `kernel/modules-root.tar.gz`
- `kernel/BUILD-REPORT.txt`
- `depthcharge/depthcharge-compile-validation.elf`
- `depthcharge/BUILD-STATUS.txt`
- `PHASE5-STATUS.txt`
- `SHA256SUMS`

## Explicit limitations

**This is an integration and compile-validation bundle only. It is not bootable,
not installable, and must not be flashed.** Phase 4 still uses a synthetic
`static_fw_config.h` placeholder; this is not a real Tarkin firmware
configuration. The bundle does not provide a complete Coreboot firmware image,
verified boot chain, Chromebook-specific display/USB/GPU/audio support, or
hardware-tested boot flow.

## Remaining engineering gates

1. Generate and review the real Tarkin firmware configuration from the matching
   Coreboot board configuration; remove the synthetic placeholder.
2. Complete kernel device-tree schema checks and review required platform drivers.
3. Define a compatible, reproducible boot-chain contract between Coreboot,
   Depthcharge, libpayload, kernel, DTB, and rootfs.
4. Add initramfs/rootfs handoff and validate kernel command-line and root device
   discovery in a non-device test environment.
5. Perform hardware validation only after the boot chain is independently
   reviewed and the user explicitly chooses a safe test plan.

No claim of Chromebook boot success is made by this phase.
