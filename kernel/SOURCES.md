# Kernel source and patch-series manifest

**Target:** ASUS Tarkin / Google Skywalker / MT8189  
**Snapshot:** 2026-12-16  
**State:** research ledger only; no source tree or patch has been imported into the build.

## Candidate upstream baseline

| Item | Recorded value |
|---|---|
| Integration base named by the public series | `linux-next` tag `next-20261210` |
| Tarkin / Skywalker board support | v2 series, posted 2026-12-11; submitted for review |
| Genio 520/720 MT8189 work | v4 series, posted against the same linux-next snapshot; submitted for review |
| Stable kernel tag selected for PRESIDENTOS | **Not selected** |
| Exact source commit pinned | `0caf783ff13f7742f816097f9beab830026a5983` (`next-20261210`) |
| Complete Chromebook boot support established | **No** |

## Pinned baseline

The tag `next-20261210` resolves to commit `0caf783ff13f7742f816097f9beab830026a5983`. This is the reproducible integration baseline named by the submitted Genio v4 and Tarkin v2 series; it is **not** a claim that those series are already merged into that commit. The baseline is recorded for later source acquisition and patch review. Any patch import must record its exact message-id, revision, prerequisites, and content hash before application.

## Public series to track

- Tarkin / Skywalker device-tree series: https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
- Tarkin board patch discussion: https://lkml.iu.edu/2612.1/10730.html
- Genio 520/720 MT8189 v4 series: https://lkml.iu.edu/2612.1/10291.html
- USB / PCIe prerequisite discussion: https://lkml.iu.edu/2612.1/10630.html
- Chromebook ARM boot flow documentation: https://docs.kernel.org/arch/arm/google/chromebook-boot-flow.html

## Integration gates

1. Re-check the latest revision and review state of every series against the pinned baseline.
2. Identify all prerequisite bindings, drivers and PHY series.
3. Confirm that the Tarkin board description matches the target Chromebook SKU and board revision.
4. Compare the Chromebook's actual storage, Wi-Fi, Bluetooth, audio and display components with the submitted board description.
5. Pin one exact kernel source commit and record all patch hashes before attempting a reproducible build.
6. Build kernel and DTB in isolated CI; keep the resulting artifacts separate from any device storage.
7. Validate boot handoff and peripherals only through an approved, non-destructive test plan.

## Explicit non-assumptions

- Genio EVK PCIe / M.2 Wi-Fi support does not prove the Chromebook's Wi-Fi module works.
- A submitted patch is not equivalent to a merged or released kernel feature.
- A DTB compiling successfully does not prove the board boots.
- No Chromebook firmware or boot firmware is modified by this project workflow.
