# Tarkin / Skywalker kernel board baseline

**Target family:** ASUS Chromebook Tarkin / Google Skywalker, MediaTek MT8189 (Kompanio 540)  
**Board models named by upstream work:** ASUS CM1405 and CM1406  
**Research snapshot:** 2026-12-16  
**Status:** integration baseline from a submitted upstream patch series; not a claim of complete Chromebook support.

## Source provenance

The board description is based on the public Tarkin device-tree v2 series:

- Cover letter: https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03@gmail.com/T/
- Patch 2/3: `arm64: dts: mediatek: Add MT8189 Skywalker platform based Tarkin`
- Integration base named by the series: linux-next `next-20261210`, commit `0caf783ff13f7742f816097f9beab830026a5983`.
- Required SoC foundation: Genio 520/720-EVK MT8189 v4 series and its prerequisites.

The board series is submitted for review. Keep its exact revision and prerequisites recorded when importing it; do not describe it as merged unless confirmed in an upstream integration tree. The board DTS is based on the ChromeOS kernel's Skywalker/Tarkin device-tree files.

## Hardware represented by the initial board description

The submitted board DTS/DTSI describes these areas:

- MT8189 SoC and MT6359 PMIC integration.
- Debug UART console.
- eMMC on `mmc0`; SD slot on `mmc1`.
- EC connection over SPI0 and its pin configuration.
- Cr50 Google security chip (TPM) on I2C.
- Battery and regulator rails.
- I2C trackpad variants: HID-over-I2C at address `0x15`, or Elan at `0x2c`. The alternate Elan device is marked for ChromeOS hardware probing rather than assumed present.
- Type-C-related board description, subject to the limitations of the SoC/PMIC support series.

These are descriptions in the submitted device tree, not proof that every device on every CM1405/CM1406 configuration is operational with a mainline kernel.

## Explicitly not provided by this initial board series

The patch author explicitly leaves these areas out pending SoC-side support:

- Internal display pipeline and panel bring-up.
- GPU / graphics acceleration.
- Audio.
- USB controller enablement for the Chromebook.
- UFS.
- PCIe.

The Genio EVK series adds a foundation for several MT8189 blocks, but EVK wiring and peripherals are not interchangeable with Chromebook wiring. In particular, its M.2 Wi-Fi example does not identify or validate the Chromebook's actual WLAN hardware.

## Required source files for a candidate tree

The read-only preflight script checks for:

- `arch/arm64/boot/dts/mediatek/mt8189.dtsi`
- `arch/arm64/boot/dts/mediatek/mt6359.dtsi`
- `arch/arm64/boot/dts/mediatek/mt8189-pinfunc.h`
- `arch/arm64/boot/dts/mediatek/mt8189-skywalker.dtsi`
- `arch/arm64/boot/dts/mediatek/mt8189-skywalker-tarkin.dts`
- The Tarkin DTB target in the MediaTek DTS Makefile.

Run:

```sh
./scripts/audit-kernel-tree.sh /path/to/linux-source
```

The audit checks file presence and include consistency. It does not compile the DTB or kernel and does not establish hardware functionality.

## Next implementation gates

1. Re-check the latest revisions and review state of the Genio and Tarkin series.
2. Resolve and pin every prerequisite patch, including pinmux, timer, UART, PHY and USB dependencies.
3. Import the board description with original SPDX/copyright notices intact.
4. Validate the DTB against the exact selected kernel tree and its binding schemas.
5. Build a minimal ARM64 kernel configuration from verified Kconfig symbols.
6. Keep display, GPU, audio, USB and WLAN support marked unavailable until their exact driver and board dependencies are established.
7. Test only through a non-destructive, isolated USB test plan; do not overwrite the Chromebook's internal storage or firmware.

## Safety and scope

PRESIDENTOS kernel work is source integration and isolated compilation. No firmware flashing, boot-firmware modification, or destructive storage writing is part of this workflow.
