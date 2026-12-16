# Phase 4 — Depthcharge ARM64 compile validation

## Goal

Resolve the merged Skywalker/Tarkin Kconfig and compile the pinned Depthcharge
source against the Phase 3 ARM64 libpayload installation and pinned Chrome EC
headers.

## Pinned inputs

- Coreboot/libpayload: `42bf1935ff55dd10da1d54091489e923b07c971c`
- Depthcharge: `092fd201fa49e5e1dd52afd9b58c574889ef77b1`
- Chrome EC headers: `6176b02273789f262bcc32dfe5a30b1dad2b9451`
- Kconfiglib: `14.1.0`

## Why this is compile-validation only

Depthcharge's Skywalker board code includes `base/static_fw_config.h`.
That header is normally generated from the matching Coreboot board firmware
configuration. The pinned Coreboot source contains Tarkin as a variant under
the shared Google Skywalker mainboard Kconfig and devicetree; the build pipeline
has not yet wired Coreboot's generated static header into this compile job.

To validate compiler, linker, Kconfig and dependency integration without
inventing hardware settings, this phase creates a clearly labelled temporary
placeholder header. Its FW_CONFIG probes intentionally evaluate false. It is
used only in the temporary CI checkout and is copied into the artifact with
a warning. The resulting ELF is **not a bootable or deployable PRESIDENTOS
bootloader** and must never be flashed or used for device testing.

The CI-only compatibility adjustments are also isolated to the temporary
checkout: initialize two KASLR locals to avoid a GCC 13 false-positive
`-Werror=maybe-uninitialized`, and include the commonlib helper declaration
used by the MTK I2C driver. Neither adjustment changes upstream source or the
PRESIDENTOS product tree.

## Checks

- Exact source revisions are verified.
- Phase 3 libpayload is built and staged from the pinned Coreboot tree.
- Skywalker/Tarkin Kconfig is resolved and required settings are checked.
- Depthcharge is compiled and linked through libpayload's ARM64 toolchain.
- The resulting ELF machine type is checked as AArch64.
- Provenance and SHA-256 checksums are retained.

## Completion boundary

This phase demonstrates that the source-level ARM64 build pipeline works.
It does not generate Coreboot firmware, a Chromebook boot image, a real
Tarkin static firmware configuration, or a hardware-tested bootloader.
No device storage or firmware is modified.

## libpayload dependency

The Phase 3 libpayload configuration must enable `CONFIG_LP_GPL=y`.
Depthcharge's MediaTek DSI power-off path uses Coreboot commonlib MIPI
command parsing; libpayload includes and links that parser only with this
option enabled. The option and its GPL-2.0 provenance are documented in
`LIBPAYLOAD-PHASE3.md`.

