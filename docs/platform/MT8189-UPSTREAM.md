# MT8189 upstream dependency tracker

**Research snapshot:** 2026-12-16  
**Target board:** Google Skywalker / Tarkin (ASUS CM1405 / CM1406)  
**Pinned integration baseline:** linux-next `next-20261210`, commit `0caf783ff13f7742f816097f9beab830026a5983`.  
**Purpose:** track upstream Linux work that PRESIDENTOS may need. This is a research ledger, not a claim that the patches are merged or that the Chromebook is supported.

## Important status vocabulary

- **Merged:** confirmed present in an upstream integration tree or released kernel.
- **Submitted:** patch series is publicly posted for review; not assumed merged.
- **Dependent:** another series relies on it.
- **Unknown:** not yet verified.

Do not turn a submitted patch into a production dependency until its revision, base commit, review state, and integration status have been checked.

## Relevant work found

| Area | Public work found | Snapshot status | PRESIDENTOS action |
|---|---|---|---|
| MT8189 base SoC and board support | Genio 520/720-EVK v4 series, based on linux-next next-20261210 | Submitted | Track exact prerequisite patches and integration status |
| Tarkin / Skywalker board description | Tarkin device-tree v2 series, based on next-20261210 | Submitted | Rebase only after prerequisites are available; review board/SKU details |
| USB controller / PHY | MT8189 USB support is listed as a prerequisite of Genio v4 | Submitted prerequisite | Determine whether Tarkin port routing and PMIC dependencies are covered |
| PCIe / Wi-Fi module | Genio v4 describes PCIe and M.2 Wi-Fi support on EVK boards | Submitted; EVK evidence only | Do not assume Chromebook WLAN hardware uses the same path |
| Display and graphics | Genio v4 explicitly excludes multimedia/graphics power domains | Not established for Tarkin | Investigate ChromeOS kernel sources and upstream display/GPU dependencies |
| Audio | Not included in initial Tarkin v2 board series | Not established | Identify codec, sound wiring, machine driver, and required firmware |
| UFS | Not included in initial Tarkin v2 board series | Not established | Verify whether this exact Chromebook SKU uses eMMC or UFS; do not infer |
| PCIe on Tarkin | Not included in initial Tarkin v2 board description | Not established | Identify actual WLAN/BT bus and board wiring |

## Dependency details to preserve during integration

The Genio 520/720-EVK v4 series is not self-contained. Its published prerequisites include the MT8189 pinmux header, MT8189 timer binding, MT8189 UART binding, MT8189 XS-PHY binding, and the MT8189 USB support series. The USB/XHCI port-binding correction is also called out as needed even though it is not listed as a formal prerequisite in the v4 cover letter. The Tarkin v2 series in turn depends on the Genio v4 base plus the MT8189 clock-controller work (reported as applied to `v7.4-next/clk`), the MT8189 Ethernet support (reported as applied to `net-next`), and the still-pending pinmux and timer work. These integration-tree claims must be rechecked before patch application.

The Tarkin v2 series is three patches: a Tarkin compatible binding, the Skywalker/Tarkin device trees, and ChromeOS trackpad probing support. Its initial hardware description does not establish display, GPU, audio, USB, UFS or PCIe functionality. The Genio EVK work does describe basic USB and PCIe support, but that is not proof of Chromebook port routing or Wi-Fi hardware compatibility.

## Key sources

- Tarkin v2 board series (11 December 2026): https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
- Tarkin v2 board patch and current omissions: https://lkml.iu.edu/2612.1/10730.html
- Genio 520/720-EVK v4, including MT8189 USB/PCIe prerequisites and multimedia/graphics exclusions: https://lkml.iu.edu/2612.1/10291.html
- Discussion of USB/PCIe prerequisites and Tarkin series: https://lkml.iu.edu/2612.1/10630.html

## Next research tasks

1. Confirm the exact model/SKU and board revision of the development Chromebook from non-sensitive device metadata.
2. Identify the exact storage type, Wi-Fi/BT chipset, audio codec, display panel, touchpad variant, and USB-C configuration from reliable board data.
3. For each required kernel series, record the latest revision, base tree/tag, prerequisites, review feedback, and whether it has landed in linux-next or a release. The current dependency map above is provisional until rechecked against the integration trees.
4. Compare the upstream device tree with the corresponding ChromeOS kernel device tree; document only differences relevant to the target SKU.
5. Select a kernel baseline only after the dependency graph is coherent.

## Safety boundary

Research and compilation stay isolated and non-destructive. No firmware flashing, boot-firmware modification, or writing experimental images to the Chromebook is part of this workflow.
