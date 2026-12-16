# MT8189 kernel patch queue

**Purpose:** reproducible integration order for the Tarkin board support candidate.  
**Selected base:** linux-next `next-20261210`, commit `0caf783ff13f7742f816097f9beab830026a5983`.  
**Rule:** apply only patches whose exact prerequisite state has been checked against this base. Do not treat a mailing-list submission as merged.

## Queue order

| Order | Series / prerequisite | Recorded identity | Integration rule |
|---:|---|---|---|
| 1 | MT8189 pinmux macro header | Message-ID `20251205064357.13591-1-ot_cathy.xu` | Check whether present in base; apply only if absent |
| 2 | MT8189 timer binding | Message-ID `20250825033136.7705-1-zhanzhan.ge` | Check whether present in base; apply only if absent |
| 3 | MT8189 UART binding | Message-ID `20261201-mt8189-dt-bindings-uart-v1-1-fc430da08e05` | Check whether present in base; apply only if absent |
| 4 | MT8189 XS-PHY binding | Message-ID `20261201-mt8189-dt-bindings-xsphy-v1-1-e56506d0ab47` | Check whether present in base; apply only if absent |
| 5 | MediaTek XHCI ports binding correction | Message-ID `20260916075745.3549953-11-wenst` | Required by Genio v4 although not included as a formal prerequisite in its cover letter; verify exact patch applicability |
| 6 | MT8189 USB v3 | Message-ID `20261210-mt8189-add-usb-support-v3-0-c013073fe561`; patch IDs `aa6927c613f8d79a12d16b541882a8cadeaecb65`, `0e1357ddfed311cefa45cc0f2aad1da344aa389f`, `4333fae81e1192f999a2ab0df2ecf151202385c9`, `ee7ff7dddcc0e998860ee38cf2da94464efbd5b9` | Explicit prerequisite of Genio v4; based on next-20261209, so verify all four patches apply to next-20261210 before accepting |
| 7 | Genio 520/720 MT8189 v4 | Message-ID `20261211-add-mediatek-genio-520-720-evk-v4-0-4f5a980f5f61`; base commit `9ee9806cc2bca9def4bc3d5c2871330c2ef82f74` | Apply after all listed prerequisites; provides MT8189 SoC DTS foundation and SPI/watchdog nodes |
| 8 | Tarkin / Skywalker board v2 | Message-ID `20261211133756.18950-4-sinha.aryan03@gmail.com` | Apply after Genio v4; adds Tarkin compatible, board DTS and trackpad prober |

## Already-present base work to verify

The Genio v4 cover letter says the system/base clock-controller and MT8189 Ethernet prerequisites were removed because they were already present in its linux-next base. Verify the actual files and commits in the checked-out base; do not reapply those series automatically.

The XHCI ports-binding correction is separately called out as required by Genio v4. Its omission from the formal prerequisite list is not evidence that it is optional.

## Validation gates

1. Clone the exact base commit and record `git rev-parse HEAD`.
2. For each dependency, first check whether its patch is already represented in the base (patch-id / commit history / expected files).
3. Apply missing patches in the order above in a disposable worktree; stop at the first conflict.
4. Record the source Message-ID, patch-id, resulting commit SHA and apply result for every patch.
5. Run the existing Tarkin source audit.
6. Build only `mt8189-skywalker-tarkin.dtb` in a separate output directory.
7. Run relevant DT schema checks where dependencies and tooling permit.
8. Keep the patch queue and build output host-side. Do not flash firmware or write to Chromebook storage.

## Board-specific limits

The Genio EVK DTS is not a Tarkin configuration. Do not copy its Type-C routing, PMIC configuration, PCIe/M.2 Wi-Fi, display, audio or connector enablement into Tarkin without evidence for the Chromebook board. The Tarkin v2 DTS intentionally leaves several peripherals disabled or absent; a successful generic MT8189 SoC build does not prove those peripherals work on the Chromebook.
