# Kernel source baseline decision

**Status:** not selected yet.  
**Target:** ASUS Tarkin / Google Skywalker / MT8189.

## Why a baseline is not pinned today

The available Tarkin v2 device-tree series is based on `linux-next next-20261210` and depends on the Genio 520/720-EVK v4 MT8189 series plus further clock, networking, pinmux, timer and other prerequisites. Selecting an arbitrary stable kernel or a newer moving branch would not provide a coherent source tree.

The Tarkin series is initial board support, not a complete laptop implementation. Its published scope explicitly omits display, GPU, audio, USB, UFS and PCIe until the relevant SoC-side support is available.

## Baseline acceptance criteria

A candidate kernel baseline must have:

1. A fixed commit ID, not only a moving branch name.
2. A recorded base tree/tag and license provenance.
3. All MT8189 SoC prerequisites applied in dependency order.
4. The Tarkin/Skywalker board series applied at the matching revision.
5. The expected DTB target present and buildable.
6. A documented list of unsupported or unverified peripherals.
7. A reproducible CI build and archived build metadata.

## Current status

| Item | Status |
|---|---|
| Kernel family | Linux |
| Architecture | ARM64 |
| SoC | MT8189 |
| Board | Tarkin / Skywalker |
| Source commit | Not pinned |
| Dependency series | Identified, exact integration not yet assembled |
| Board DTB | Not yet built |
| Hardware boot | Not tested |

## References

- Tarkin v2 series: https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
- Genio 520/720-EVK v4 series: https://lkml.iu.edu/2612.1/10291.html
- Kernel Chromebook boot flow: https://docs.kernel.org/arch/arm/google/chromebook-boot-flow.html
