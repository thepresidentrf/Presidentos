# Kernel integration — full compile milestone

The full compile entry point is `scripts/build-kernel-tarkin.sh`.

It first runs the read-only Tarkin source audit, creates an isolated ARM64 `defconfig`, merges the small platform fragment, and checks that the MediaTek ARM64, modules and Device Tree options survive `olddefconfig`. It then builds:

- ARM64 kernel `Image`;
- kernel modules;
- `mt8189-skywalker-tarkin.dtb`.

Modules are staged under `modules-root/`. The script writes `BUILD-REPORT.txt` and SHA-256 checksums. All outputs stay in a separate, initially empty host-side directory.

## Host requirements

- Linux build host
- GNU make
- AArch64 cross compiler (default prefix: `aarch64-linux-gnu-`)
- Standard Linux kernel build dependencies for the selected source revision
- A patched source tree that passes `scripts/audit-kernel-tree.sh`

Example:

```sh
CROSS_COMPILE=aarch64-linux-gnu- JOBS=2 \
  ./scripts/build-kernel-tarkin.sh \
  /path/to/patched-linux-source \
  /path/to/empty-build-output
```

## Important status boundary

The config fragment is intentionally small. It selects the MediaTek ARM64 platform and standard Device Tree/module support; it is not yet a complete production Chromebook config. Driver coverage, storage boot path, ChromeOS handoff, suspend/resume, Wi-Fi, Bluetooth, audio, display, camera and USB routing still require board-specific evidence and testing.

A successful build proves that the selected source compiles. It does not prove that the Chromebook boots or that its peripherals work. No firmware is changed and no data is written to the Chromebook.
