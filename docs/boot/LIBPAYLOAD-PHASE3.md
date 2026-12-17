# Phase 3 — build libpayload for ARM64

## Objective

Turn the Phase 1 configuration into a real ARM64 libpayload static library
and an isolated installation tree that can be consumed by the next build
stage. This is a build-host operation only.

## Pinned inputs

- Coreboot source revision: `42bf1935ff55dd10da1d54091489e923b07c971c`
- PRESIDENTOS config: `boot/libpayload/presidentos-tarkin_defconfig`
- Cross compiler prefix: `aarch64-linux-gnu-`
- Required coreboot submodule: `3rdparty/vboot`

## License and MIPI support

The ARM64 payload configuration enables `CONFIG_LP_GPL=y`. This includes
Coreboot's GPL-2.0 commonlib components, including the MIPI panel command
parser required by the MediaTek DSI display path. Keep the corresponding
license notices and source provenance with redistributed builds.

## Build

On an Ubuntu/Debian ARM64-capable cross-build host:

```sh
sudo apt-get update
sudo apt-get install -y git build-essential flex bison libncurses-dev \
  gcc-aarch64-linux-gnu binutils-aarch64-linux-gnu python3
git clone https://github.com/coreboot/coreboot.git coreboot
git -C coreboot checkout 42bf1935ff55dd10da1d54091489e923b07c971c
git -C coreboot submodule update --init 3rdparty/vboot
bash scripts/build-libpayload-phase3.sh coreboot
```

The script verifies the exact source revision and vboot submodule, refuses
to overwrite an existing output or configuration, generates the Phase 1
defconfig, builds libpayload, installs it under a staging directory, checks
that the archive contains AArch64 objects, and records SHA-256 checksums.

## CI artifact

The Phase 3 workflow uploads:
- `libpayload-arm64-install.tar.gz` — isolated libpayload installation.
- `libpayload.config` — resolved build configuration.
- `coreboot-source-commit.txt` and `cross-compiler-prefix.txt`.
- `SHA256SUMS` — checksums for provenance files.

## Completion boundary

Phase 3 succeeds when the ARM64 libpayload library builds, the staged
installation contains the required headers, linker script and compiler
wrapper, and the archive is confirmed to contain AArch64 objects.

This is not a Depthcharge binary, coreboot firmware image, Chromebook boot
image, or hardware boot test. Nothing is flashed and no Chromebook storage
or firmware is modified. The generated library is an intermediate build
artifact, not a standalone bootloader.


## Depthcharge interfaces included for compile validation

The Phase 3 profile now builds the upstream vboot firmware and TPM libraries (CONFIG_LP_VBOOT_LIB=y and TPM 2.0 mode). These provide the real vboot API and TPM symbols consumed by the pinned Depthcharge source; the Phase 4 script checks that both archives are staged before compiling.

The profile also includes the ARM architectural timer implementation and the generic 8250-compatible serial console implementation. The timer driver reads the ARM architectural counter and requires the counter frequency register to be initialized by earlier firmware. The serial implementation uses the coreboot serial descriptor and is not proof that the Tarkin board's physical UART wiring or register compatibility has been validated. These are compile/link dependencies only at this stage; hardware behavior remains unverified.
