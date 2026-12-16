# Development Chromebook — reported baseline

**Status:** user-reported inventory; not independently probed by the project tooling.  
**Last recorded:** 2026-12-07 to 2026-12-16.

## Device identity

| Field | Reported value |
|---|---|
| Manufacturer / model family | ASUS Chromebook |
| Board / platform | Tarkin / Google Skywalker |
| SoC | MediaTek MT8189 (Kompanio 540) |
| Customization ID | CM1406 |
| Firmware build string | `Google_Tarkin.16378.375.0` |
| ChromeOS build | `16868.39.0` |
| Channel | stable |
| Architecture | ARM64 |

## Confidence and limitations

These values were reported during earlier project troubleshooting. They are a useful starting point, not a complete hardware inventory and not a substitute for checking the exact device at build/test time.

The CM1406 identifier must be retained when reviewing board-specific device trees. Do not silently substitute test results from a CM1405 or a generic MT8189 development board.

## Still to identify

- Exact board revision and SKU/revision values exposed by non-sensitive platform metadata.
- Storage controller and actual storage type.
- Display panel and display bridge configuration.
- GPU and multimedia integration.
- Wi-Fi and Bluetooth chipset, bus, and firmware requirements.
- Audio codec, amplifiers, microphones, and speaker routing.
- Touchpad variant (HID-over-I2C or Elan) and touchscreen presence, if any.
- USB-C port wiring, charging, and display-alt-mode capabilities.
- Camera and other optional peripherals.

## Collection policy

Only collect hardware identifiers and public platform metadata needed for compatibility. Never collect or commit serial numbers, account names, device-owner identifiers, Wi-Fi passwords, cookies, tokens, private keys, or personal files.

Do not run commands that alter firmware, boot configuration, partitions, or device storage as part of inventory collection.


## Read-only inventory helper

The repository includes `scripts/collect-device-baseline.sh` for collecting a compatibility-oriented report from a Linux session:

```bash
bash scripts/collect-device-baseline.sh
```

It reports device-tree model/compatible strings, architecture, kernel, CPU/memory summary, block-device model names, platform-device names, network-interface names, and USB vendor/product identifiers when available. It deliberately omits serial numbers, MAC addresses, credentials, and personal files. Review the output before sharing it; do not commit a raw report if it contains unexpected local information.
