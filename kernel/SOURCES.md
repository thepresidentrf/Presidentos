# Kernel source and patch-series manifest

**Target:** ASUS Tarkin / Google Skywalker / MT8189  
**Snapshot:** 2026-12-16  
**State:** research ledger; the full upstream candidate series and kernel source are not yet imported into the PRESIDENTOS kernel build.

## Candidate upstream baseline

| Item | Recorded value |
|---|---|
| Integration base named by the public series | `linux-next` tag `next-20261210` |
| Exact source commit | `0caf783ff13f7742f816097f9beab830026a5983` |
| Annotated tag object | `9ee9806cc2bca9def4bc3d5c2871330c2ef82f74` |
| Tarkin / Skywalker board support | v2 series, posted 2026-12-11; patches 1/3 and 2/3 not confirmed applied in the checked thread |
| Tarkin ChromeOS trackpad probing | Patch 3/3 applied to ChromeOS `for-next`, commit `f7f3a34dd8db7dbb19b2373f30a8704997a22a57` |
| Genio 520/720 MT8189 work | v4 series, posted against the same linux-next snapshot; submitted for review |
| Stable kernel tag selected for PRESIDENTOS | **Not selected** |
| Complete Chromebook boot support established | **No** |

The `next-20261210` baseline is the reproducible integration base named by the submitted series. It does not mean those series are already merged into that commit. The ChromeOS `for-next` application of the trackpad-prober patch is separate from mainline Linux integration.

See [verified integration status](INTEGRATION-STATUS.md) for per-patch state and implementation gates.

## Public series to track

- Tarkin / Skywalker board series: https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
- Genio 520/720-EVK MT8189 v4 series: https://lkml.iu.edu/2612.1/10291.html
- USB / PCIe prerequisite discussion: https://lkml.iu.edu/2612.1/10630.html
- Tarkin v2 board patch discussion: https://lkml.iu.edu/2612.1/10730.html
- Chromebook ARM boot flow documentation: https://docs.kernel.org/arch/arm/google/chromebook-boot-flow.html

The Tarkin v2 series adds a compatible binding, the Skywalker/Tarkin device trees, and ChromeOS trackpad probing. Its initial board description covers debug UART, eMMC, SD, PMIC, EC on SPI0, Cr50 TPM, battery, trackpad variants and Type-C-related configuration. It explicitly leaves display, GPU, audio, Chromebook USB controller enablement, UFS and PCIe out pending SoC-side support. See [Tarkin board baseline](TARKIN-BOARD-BASELINE.md).

## Dependency details

The Genio 520/720-EVK v4 series is not self-contained. Its published prerequisites include MT8189 pinmux definitions, timer and UART bindings, XS-PHY binding support, and MT8189 USB controller support. The USB/XHCI port-binding correction is also called out as needed. Its v4 cover letter says the system/base clock-controller and Ethernet prerequisites were removed because they were already present in the named linux-next base.

The Tarkin v2 series relies on the Genio v4 base plus the MT8189 clock-controller and Ethernet work, as well as pinmux and timer dependencies. Recheck all prerequisites against the exact source tree before patch application.

## Integration gates

1. Re-check the latest revision and review state of every series against the pinned baseline.
2. Identify all prerequisite bindings, drivers and PHY series.
3. Confirm that the Tarkin board description matches the target Chromebook SKU and board revision.
4. Compare the Chromebook's actual storage, Wi-Fi, Bluetooth, audio and display components with the submitted board description.
5. Pin one exact kernel source commit and record all patch hashes before attempting a reproducible build.
6. Build kernel and DTB in isolated CI; keep the resulting artifacts separate from any device storage.
7. Validate boot handoff and peripherals only through an approved, non-destructive test plan.

## Explicit non-assumptions

- Genio EVK PCIe / M.2 Wi-Fi support does not prove the Chromebook WLAN hardware works.
- A DTB compiling successfully does not prove the board boots.
- No Chromebook firmware or boot firmware is modified by this project workflow.
