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

- The repository contains board-baseline documentation and a read-only source-tree audit.
- Synthetic unit tests validate that audit's pass/fail behavior.
- The audit is not a kernel build, DTB build, schema validation or hardware test.
- No upstream kernel source tree or patch queue has yet been imported into the PRESIDENTOS build.
- The repository/Python checks passed at commit `be0e5519087c16a8f6ab3ddb0918e6c3b8084552`.
- The minimal and XFCE rootfs jobs in that same workflow run were cancelled before validation; they need a fresh run.

## Next gates

1. Reconcile all prerequisites against the exact linux-next commit, including the USB v2/v3 base mismatch.
2. Record the exact patch revisions and hashes, then import only a coherent series.
3. Build the Tarkin DTB and validate its bindings against the selected kernel source.
4. Create a minimal ARM64 kernel configuration only after the actual source tree is present.
5. Keep all compilation and image generation isolated; no firmware or internal-storage writes.
