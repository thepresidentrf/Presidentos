# Phase 2 — Depthcharge Tarkin configuration

## Objective

Prepare and audit the bootloader configuration for the ASUS Tarkin /
Google Skywalker MT8189 Chromebook. The upstream configuration is split
into two fragments and must be combined without losing either layer:

1. `configs/config.baseboard.skywalker` — shared Skywalker baseboard.
2. `configs/config.tarkin` — Tarkin-specific EC, keyboard matrix and panel.

## Pinned upstream source

- Repository: [coreboot/depthcharge](https://github.com/coreboot/depthcharge)
- Exact revision: `092fd201fa49e5e1dd52afd9b58c574889ef77b1`
- The source revision and both fragments are pinned by the Phase 2 checker.

## What the checker validates

- The two fragments merge without conflicting duplicate symbols.
- ARMv8 is selected and the board directory is `skywalker`.
- MT8189 I2C/GPIO, MediaTek storage/video, TPS6699X EC, MKBP V30 keyboard
  matrix and BOE NV140FHM panel options are present.
- Every merged symbol is defined in the pinned Depthcharge Kconfig tree.
- The Skywalker board Kconfig, Makefile and source files needed by this
  configuration exist.

The output is a merged configuration fragment and a provenance manifest in
`out/depthcharge-phase2/`.

## Reproduce

```sh
sudo apt-get update
sudo apt-get install -y git python3
git clone https://github.com/coreboot/depthcharge.git depthcharge
git -C depthcharge checkout 092fd201fa49e5e1dd52afd9b58c574889ef77b1
python3 scripts/prepare-depthcharge-phase2.py depthcharge
```

## Important boundary

This phase produces and statically audits the combined configuration
fragment. It does **not** resolve Kconfig dependencies, compile Depthcharge,
build coreboot, generate a boot image, flash firmware or write to Chromebook
storage. Actual Depthcharge compilation depends on a built and installed
libpayload tree from Phase 1, plus the required EC headers and build
environment. The separate Phase 1 CI job currently validates its generated
ARM64 configuration; it does not yet produce the installed libpayload
toolchain needed for a Depthcharge binary.
