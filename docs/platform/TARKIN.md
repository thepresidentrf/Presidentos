# ASUS Tarkin / Google Skywalker — platform research

**Status:** preliminary research, not a hardware support claim.  
**Target:** ASUS Chromebook Tarkin, Google Skywalker platform, MediaTek MT8189 (Kompanio 540).

## Confirmed platform identity

The ChromiumOS device information table identifies ASUS Chromebook CM14 (CM1405) as Tarkin / Skywalker, ARM64, MT8189. The Linux kernel discussion for Tarkin explicitly describes the ASUS CM1405 and CM1406 family as MT8189 Skywalker devices. The exact SKU and component variants of the development Chromebook must still be inventoried before selecting a final device tree.

## Linux support status observed on 2026-12-16

A December 2026 upstream Linux patch series proposes initial device-tree support for Tarkin / Skywalker. The proposed board description covers currently supported interfaces including debug UART, eMMC and SD slot, PMIC, embedded controller on SPI, keyboard, battery, GSC TPM, Type-C ports, and touchpad probing.

The same series explicitly leaves display, GPU, audio, USB, UFS, and PCIe out pending additional upstream SoC support. Therefore this patch series is a starting point for research, not evidence that the full Chromebook works with a mainline kernel.

The series reports testing on an ASUS Chromebook CM1405. Do not assume every CM1406 hardware variant is identical without checking the actual device identifiers and component inventory.

## Boot model

Modern device-tree Chromebooks commonly use Depthcharge. The Linux kernel documentation describes Depthcharge selecting a device tree from a FIT image using board, revision, and SKU information. PRESIDENTOS must therefore research the actual Tarkin boot handoff and supported image format; a generic UEFI/PC installer flow must not be assumed.

## Required validation matrix

| Subsystem | Current research status | Acceptance evidence required |
|---|---|---|
| Boot handoff | Chromebook-specific; details to verify | Documented Tarkin handoff and successful controlled test |
| Device tree | Initial Tarkin/Skywalker proposal exists | Exact board/SKU match and validation |
| eMMC / SD | Present in proposed board description | Read-only identification and functional tests |
| Keyboard / EC | Present in proposed board description | Input and EC event tests |
| Touchpad | Variant probing required | Identify actual touchpad and validate input |
| Display | Not covered by cited initial upstream series | Panel initialization and stable graphical output |
| GPU | Not covered by cited initial upstream series | Acceleration and rendering tests |
| Audio | Not covered by cited initial upstream series | Playback/capture tests |
| USB / USB-C | Type-C port description exists; USB controller support incomplete in cited series | Enumerate devices and validate data/power roles |
| Wi-Fi / Bluetooth | Not established by this research | Identify chipset, firmware/license requirements, and test |
| Battery / charging | Battery and PMIC represented in proposed description | Capacity, charging, thermal, and power reporting tests |
| Suspend / resume | Not established by this research | Repeated suspend/resume and wake-source tests |

Use these states consistently: **not researched**, **known unsupported**, **in development**, **build-tested**, **hardware-tested**.

## Sources

- ChromiumOS device information: https://www.chromium.org/chromium-os/developer-information-for-chrome-os-devices/
- Linux kernel mailing-list patch series, v2 (11 December 2026): https://lkml.iu.edu/2612.1/10728.html
- Linux kernel Chromebook boot-flow documentation: https://docs.kernel.org/arch/arm/google/chromebook-boot-flow.html

## Safety and development boundary

All research and build work must remain non-destructive and isolated. Do not flash firmware, alter boot firmware, or write experimental images to the Chromebook as part of routine development. A successful build is not proof of boot compatibility.
