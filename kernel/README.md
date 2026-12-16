# Linux kernel integration

PRESIDENTOS uses the Linux kernel, but the target is not a generic ARM64 computer. Kernel integration must be tied to the exact Tarkin/Skywalker board description and its dependency series.

## Current evidence

- The Tarkin v2 device-tree series describes ASUS CM1405/CM1406 on MT8189 Skywalker and is based on `linux-next next-20261210`.
- The Tarkin series depends on the Genio 520/720-EVK v4 MT8189 base series and its prerequisites.
- The initial Tarkin board series covers a limited set of board devices. It explicitly leaves display, GPU, audio, USB, UFS and PCIe out pending SoC-side support.
- Genio EVK support is not proof of Chromebook peripheral wiring or compatibility.

See [MT8189 upstream tracker](../docs/platform/MT8189-UPSTREAM.md), [candidate source manifest](SOURCES.md) and [boot-chain requirements](../docs/platform/BOOT-CHAIN.md).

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

The audit does not download, patch, configure, compile, or install a kernel. It only reports whether the expected source files are present.

## Why there is no kernel defconfig yet

A board-specific config must be based on verified Kconfig symbols from the exact selected kernel revision and on the drivers actually present for this board. Guessing symbols or enabling generic MTK options would create a misleading config that might compile without supporting the Chromebook.

The next kernel milestone is to pin a coherent upstream base plus all required dependencies, then generate and validate a config against that exact tree. Until then, no kernel binary or DTB is advertised as a PRESIDENTOS build.
