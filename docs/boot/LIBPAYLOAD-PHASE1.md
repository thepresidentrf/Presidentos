# Phase 1 — libpayload ARM64 configuration baseline

## Goal

Generate and validate a reproducible ARM64 libpayload `.config` for the
PRESIDENTOS Tarkin/Skywalker research boot path. This phase is configuration
only: it does not build a payload binary, install anything on the Chromebook,
write firmware, or modify device storage.

## Pinned upstream source

- Project: [coreboot](https://github.com/coreboot/coreboot)
- Revision: `42bf1935ff55dd10da1d54091489e923b07c971c`
- Upstream generic ARM64 baseline:
  [`payloads/libpayload/configs/config.arm64-generic`](https://github.com/coreboot/coreboot/blob/42bf1935ff55dd10da1d54091489e923b07c971c/payloads/libpayload/configs/config.arm64-generic)

The PRESIDENTOS defconfig is based on that exact upstream file and is kept
separately so the project can review its intended settings.

## Configuration requirements

- ARM64 selected; x86 architectures disabled.
- Leave console initialization to the next payload stage.
- Use the coreboot video console interface.
- Enable the generic USB, EHCI and XHCI options.
- Enable the ARM64 Cortex-A53 erratum 843419 workaround.
- Keep libpayload storage support disabled.
- Keep the serial console disabled in this baseline.

These are configuration choices, not proof that the Chromebook's USB,
display, or input devices work with libpayload. Board-specific driver support
must be assessed separately.

## Reproduce Phase 1

Use a clean checkout of the pinned coreboot revision. On a Debian/Ubuntu
build host, install the host-side Kconfig prerequisites:

```sh
sudo apt-get update
sudo apt-get install -y git build-essential flex bison libncurses-dev
git clone https://github.com/coreboot/coreboot.git coreboot
git -C coreboot checkout 42bf1935ff55dd10da1d54091489e923b07c971c
bash scripts/prepare-libpayload-phase1.sh coreboot
```

The script verifies the exact source revision, places the PRESIDENTOS
defconfig in the temporary source checkout, runs only the defconfig target,
checks the generated settings, and copies the result to
`out/libpayload-phase1/`.

The GitHub Actions workflow performs the same operation and retains the
generated configuration as a short-lived artifact.

## Completion boundary

Phase 1 is complete when the generated `.config` passes every required
setting check. No payload compilation, firmware build, firmware flashing,
boot-chain replacement, or device-storage write is part of this phase.
