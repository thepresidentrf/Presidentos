# MT8189 / Tarkin integration status

**Checked:** 2026-12-16  
**PRESIDENTOS branch:** `dev/rebuild-from-zero`  
**Kernel baseline candidate:** linux-next `next-20261210`, commit `0caf783ff13f7742f816097f9beab830026a5983`

This file separates upstream review state from PRESIDENTOS implementation state. Nothing here claims a bootable Chromebook kernel.

## Tarkin v2 series (3 patches)

Public thread: https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03@gmail.com/T/

| Patch | Subject | Verified state on 2026-12-16 |
|---|---|---|
| 1/3 | Add Google Tarkin DT compatible | Rob Herring Acked-by is present; no application confirmation found in the thread snapshot |
| 2/3 | Add MT8189 Skywalker / Tarkin device tree | Submitted against `next-20261210`; no application confirmation found in the thread snapshot |
| 3/3 | ChromeOS trackpad probing for Tarkin | Applied to ChromeOS `linux.git` `for-next`, commit `f7f3a34dd8db7dbb19b2373f30a8704997a22a57` |

The third patch being applied to the ChromeOS for-next tree does not mean the Tarkin board DTS or the MT8189 SoC foundation is merged into mainline Linux.

## Genio MT8189 foundation

Public v4 series: https://lkml.iu.edu/2612.1/10291.html

The series is based on linux-next `next-20261210` and lists these prerequisites:

- MT8189 pinmux macro header.
- MT8189 timer binding.
- MT8189 UART binding.
- MT8189 XS-PHY binding.
- MT8189 USB controller support (the cover letter names USB v2).
- MediaTek XHCI ports-binding correction (explicitly noted as needed although not listed as a formal prerequisite).

The v4 series describes SoC enablement for CPU, system/base clocks, SPMI/regulators, power domains (excluding multimedia/graphics), UART, eMMC/SD, watchdog, timer, efuse/socinfo, ADC, PCIe, Ethernet, SPI, CAN and USB controllers.

The v4 cover letter says the system/base clock-controller and Ethernet prerequisites had been removed because they were already present in its linux-next base. This must be checked against the exact source tree before integration.

### USB / Type-C dependency caution

A newer MT8189 USB v3 series was posted after the v2 series named by Genio v4. The v3 series is based on `next-20261209`, while Genio v4 uses `next-20261210`. It must not be substituted blindly: first verify its patch contents and whether it applies cleanly to the selected `next-20261210` base.

The Genio v4 SoC description adds XHCI, SSUSB and USB PHY nodes. Its common Genio EVK DTS enables selected Type-C and internal ports, but specifically does not fully enable Type-C port 0 because that requires MT6375 PMIC support not yet available upstream at the time of posting.

This is not equivalent to Chromebook USB support. The Tarkin board series explicitly leaves Chromebook USB controller enablement out. Do not copy Genio EVK connector routing or assume its Type-C configuration matches Tarkin.

The Genio EVK board files are not Tarkin board files. The EVK's PCIe/M.2 Wi-Fi, USB connectors, audio jacks and display connectors do not establish that the Chromebook's corresponding devices work.

## Tarkin hardware scope in the submitted DTS

The board description includes the MT8189/MT6359 platform, debug UART, eMMC, SD slot, EC over SPI, Cr50 TPM, battery/regulator rails, trackpad probing and Type-C-related board description.

The board patch explicitly leaves internal display/panel, GPU, audio, Chromebook USB controller enablement, UFS and PCIe out pending SoC-side support. Keep these marked unsupported until a complete dependency chain is verified.

## PRESIDENTOS implementation state

### Kernel compile result — 2026-12-16

The isolated GitHub Actions kernel build completed successfully.

- Workflow run: https://github.com/thepresidentrf/Presidentos/actions/runs/49808926522
- Build commit: `77e0f55a5d5448f6652948ef85a8fe0347be8840`
- Baseline: linux-next `next-20261210`, commit `0caf783ff13f7742f816097f9beab830026a5983`
- Result: ARM64 `Image`, Tarkin DTB, kernel modules and build metadata were generated.
- All build, module packaging and artifact upload steps completed successfully.
- Artifact: [presidentos-tarkin-kernel-arm64](https://github.com/thepresidentrf/Presidentos/actions/runs/49808926522/artifacts/17008484406)
- Artifact SHA-256: `913838fdee369d54c88c611bc4ae58ab45aadd0958519df73797d0a5c111f5f4`
- Artifact retention expiry reported by GitHub: 2026-12-30.

The artifact contains the patch application report, ARM64 Image, `mt8189-skywalker-tarkin.dtb`, packaged modules, `.config`, `BUILD-REPORT.txt` and `SHA256SUMS`.

**Validation boundary:** this proves that the selected source and patch set compile together in CI. It does not prove that the Chromebook boots, that its display/GPU/touchpad/Wi-Fi/audio/USB all work, or that the image is ready to install. No firmware or internal storage was modified.

- The repository contains board-baseline documentation and a read-only source-tree audit.
- Synthetic unit tests validate that audit's pass/fail behavior.
- The kernel build is isolated in CI; the generated artifact is not installed on a device.
- The kernel workflow used commit `77e0f55a5d5448f6652948ef85a8fe0347be8840`; later desktop changes on `dev/rebuild-from-zero` are separate from that build.

## Next gates

1. Inspect the generated `BUILD-REPORT.txt`, `SHA256SUMS`, final kernel configuration and patch application report.
2. Run kernel DT binding/schema checks for the MT8189/Tarkin DTS against the exact selected source.
3. Review the configuration for required Chromebook platform features and identify missing drivers without assuming unsupported board wiring.
4. Continue the rootfs/desktop integration and verify the build pipeline independently.
5. Keep device boot, firmware changes and internal-storage writes out of this phase; no Chromebook hardware validation has been performed.

## Update — workflow #320 (2026-12-20)

The current CI run completed all six jobs successfully:
https://github.com/thepresidentrf/Presidentos/actions/runs/50634918332  
Commit: `4bc023ff1ad9764264a8f11559e11e98a751fd36`

The integration workflow successfully fetched/applied the recorded dependency queue (including MT8189 USB v3, Genio v4 and Tarkin/Skywalker v2) against the pinned linux-next baseline, then compiled the ARM64 Image, modules and Tarkin DTB. This supersedes the older note that the patch queue had not yet been imported into the build pipeline. It remains a CI compile result only.

Important distinction: the patch queue provides SoC-level USB support and builds with the Tarkin board description, but the current source audit does not establish that the Chromebook's physical USB-C/USB-A port path is correctly enabled or electrically routed. No actual CM1406 USB host test has been performed. Firmware/FIT acceptance, runtime board IDs, load contract and whole-disk partition layout remain unresolved.

The matching candidate artifact is still explicitly marked non-bootable and non-deployable. No firmware or internal storage was modified.
