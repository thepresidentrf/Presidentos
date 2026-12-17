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

## vboot API dependency correction

The failed build exposed a source-version mismatch: the pinned Depthcharge
source calls `vb2api_nv_set` and uses localization/diagnostics NV parameters,
while the vboot_reference revision recorded by the pinned Coreboot checkout
did not provide that API.

The CI workflow now explicitly checks out vboot_reference commit
`7fc655b82135d4c92f0d0fcacec3d956a7fe8cae`, which introduces
`vb2api_nv_set` and the corresponding NV parameter definitions, before
building libpayload. The build script verifies the exact vboot revision and
checks that the declarations are present. This is a deliberate dependency
override; it does not change the pinned Coreboot source commit.

The next CI run must prove that this combination is source-compatible and
links successfully. Even a successful compile with the synthetic static
firmware configuration remains compile-validation only, not a bootable or
deployable bootloader. Real Tarkin firmware configuration and hardware
validation remain separate gates.

## Latest CI result — 2026-12-16

The compile-validation workflow was rerun on commit
`ece45a13872f23a00a9fc72b14376caff61ecac4`:

- Workflow: https://github.com/thepresidentrf/Presidentos/actions/runs/49835625399
- Result: **failed during the Depthcharge compile step**.
- Phase 3 libpayload build and Kconfig resolution completed before compilation.
- The compiler reported missing vboot API declarations/constants in
  `src/vboot/ui/screens.c`: `vb2api_nv_set`,
  `VB2_NV_LOCALIZATION_INDEX`, and `VB2_NV_DIAG_REQUEST`.
- No compile-validation ELF was produced and no artifact was uploaded.

This is a dependency/header integration failure, not evidence of a working
bootloader. The next investigation is to trace the exact pinned vboot headers
and build include paths used by Depthcharge, then determine whether the
matching vboot API revision is initialized and exported as expected. Do not
silence these errors with local stub declarations: the API contract must be
resolved from the pinned upstream sources.



## Latest CI result — 2026-12-16 (include-path regression isolated)

The vboot API alignment checks passed on commit `f4734a7ee342278880881bd19122084f0be8f69b`,
and compilation advanced beyond the previous missing vboot declarations. The
next failure was `fatal error: arch/arm/boot.h: No such file or directory`.

Inspection of the compiler command showed that the workflow passed
`CFLAGS="-I.../vboot/firmware/2lib/include"` on the make command line. This
overrode Depthcharge's normal CFLAGS, removing its source include directories,
including `-I$(src)/src/`. The header exists in the pinned Depthcharge source
at `src/arch/arm/boot.h`; this was a build invocation regression, not a
missing upstream source file.

The build script now patches only the temporary CI checkout's Makefile to
append the vboot 2lib include path to Depthcharge's native `INCLUDES`
variable, and no longer overrides `CFLAGS`. This preserves the project's
standard include paths and compiler options. The next workflow run must verify
that compilation passes this point and expose any subsequent genuine errors.


## vboot NV API mismatch — 2026-12-16

The latest compile log confirms that the include-path regression is fixed:
Depthcharge's own source headers are now found, and compilation reaches
`src/vboot/ui/screens.c`. The remaining errors are not missing include paths.

Inspection of the exact pinned vboot API shows that the NV setter is
`vb2_nv_set()`, declared in `firmware/2lib/include/2nvstorage.h`, not
`vb2api_nv_set()`. The same header defines
`VB2_NV_LOCALIZATION_INDEX` and `VB2_NV_DIAG_REQUEST`. The temporary
Depthcharge compile checkout is now patched to include `2nvstorage.h` and
use the real `vb2_nv_set()` API at both call sites. The preflight check now
verifies the actual declaration rather than searching for the obsolete name.

This is a narrow source-compatibility patch for compile validation; the next
CI run must confirm it compiles and reveal any further issues. No firmware
image or device-ready bootloader is claimed.


## Link-stage dependency diagnosis — 2026-12-17

The run on commit 6863b425d139a234ea55fb59b0b6d77f0c7027a0 passed source compilation but failed at the final link. The unresolved symbols identified three omissions in the Phase 3 libpayload profile:

- vboot API and TPM functions: the upstream vboot_fw.a and tlcl.a libraries were not enabled because CONFIG_LP_VBOOT_LIB was unset. This also omitted libpayload's vboot_get_context() implementation.
- timer_raw_value() and timer_hz(): the ARM64 architectural timer driver was not selected.
- serial_console_init() and serial output functions: the generic serial console implementation was disabled.

The Phase 3 defconfig now enables the upstream vboot/TPM libraries, the ARM64 architectural timer, and the generic 8250-compatible serial console. Phase 3 verifies that the vboot and TPM archives exist. Phase 4 independently checks the resolved configuration and staged archives before attempting the Depthcharge link. No stub symbols are added.

This remains a compile/link validation configuration. The ARM timer's frequency initialization and the physical Tarkin UART's compatibility must be confirmed in a real, separately reviewed hardware integration. A successful CI link will not make the synthetic-static-FW-config artifact deployable.
