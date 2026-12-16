# Linux kernel integration

PRESIDENTOS uses the Linux kernel, but the target is not a generic ARM64 computer. Kernel integration must be tied to the exact Tarkin/Skywalker board description and its dependency series.

## Current evidence

- The Tarkin v2 device-tree series describes ASUS CM1405/CM1406 on MT8189 Skywalker and is based on `linux-next next-20261210`.
- The Tarkin series depends on the Genio 520/720-EVK v4 MT8189 base series and its prerequisites.
- The Genio v4 cover letter explicitly lists the MT8189 USB v3 series as a prerequisite, along with pinmux, timer, UART, XS-PHY and XHCI ports-binding work.
- The initial Tarkin board series covers a limited set of board devices. It leaves display, GPU, audio, USB, UFS and PCIe out pending SoC-side support.
- Genio EVK support is not proof of Chromebook peripheral wiring or compatibility.

See [MT8189 upstream tracker](../docs/platform/MT8189-UPSTREAM.md), [candidate source manifest](SOURCES.md), [patch queue and dependency order](PATCH-QUEUE.md), [integration status](INTEGRATION-STATUS.md), [Tarkin board baseline](TARKIN-BOARD-BASELINE.md) and [boot-chain requirements](../docs/platform/BOOT-CHAIN.md).

## Required source-tree checks

Before any kernel build is attempted, the selected source tree must contain:

- ARM64 kernel build system.
- MT8189 SoC device-tree source.
- Skywalker common device-tree source.
- Tarkin board device-tree source.
- The matching board compatible string and DTB build target.

Run the read-only audit:

```sh
./scripts/audit-kernel-tree.sh /path/to/linux-source
```

## First compile milestone: Tarkin Device Tree

The first build step is deliberately limited to the Tarkin device tree. It does not yet build a kernel Image, modules, or a bootable USB image.

On a Linux build host with GNU make, `dtc`, and an AArch64 cross compiler installed:

```sh
CROSS_COMPILE=aarch64-linux-gnu- JOBS=2 \
  ./scripts/build-kernel-tarkin-dtb.sh \
  /path/to/linux-source \
  /path/to/empty-build-output
```

The script runs the source audit, configures an isolated ARM64 output directory with the selected tree's `defconfig`, builds only `mt8189-skywalker-tarkin.dtb`, and records a SHA-256 checksum and build-scope note. It refuses to overwrite a non-empty output directory and refuses to put build output inside the kernel source tree.

A successful DTB build proves only that the selected sources compile into a device tree. It does not prove boot compatibility or peripheral operation.

## Why there is no PRESIDENTOS kernel defconfig yet

A board-specific config must be based on verified Kconfig symbols from the exact selected kernel revision and on the drivers actually present for this board. Guessing symbols or enabling generic MTK options would create a misleading config that might compile without supporting the Chromebook.

The next kernel milestone is to pin a coherent upstream base plus all required dependencies, then generate and validate a config against that exact tree. Until then, no kernel binary or DTB is advertised as a tested PRESIDENTOS build.

## Non-destructive build boundary

These scripts only compile into a separate host-side output directory. They do not install a kernel, flash firmware, alter boot firmware, or write experimental images to the Chromebook.

## Current build tooling

The isolated Tarkin DTB build entry point is `scripts/build-kernel-tarkin-dtb.sh`. Its shell syntax and safety checks are part of the repository test workflow; the script must be run only after the selected kernel source tree passes the board audit.
