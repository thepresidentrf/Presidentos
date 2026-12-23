# ASUS CM1406 / Tarkin runtime board profile

**Profile status:** device identifiers observed; FIT match and boot compatibility remain unverified.

## Runtime identifiers observed on the user's CM1406

The following values were read from ChromeOS's live Coreboot Device Tree:

| Property | Bytes (big-endian) | Integer |
|---|---:|---:|
| `/firmware/coreboot/board-id` | `00 00 00 03` | `3` |
| `/firmware/coreboot/sku-id` | `00 00 10 05` | `4101` |

The platform identity observed elsewhere on the device is `google,tarkin` (ASUS CM1406, MediaTek MT8189).

These are runtime observations from one device. They do not establish that another CM1406 has the same board ID/SKU, nor do they identify the panel, USB-C routing, or every component variant.

## Depthcharge FIT compatible candidates

Based on the Depthcharge FIT matching order documented in the project's boot-chain research, the candidate compatible strings for this device are:

1. `google,tarkin-rev3-sku4101`
2. `google,tarkin-rev3`
3. `google,tarkin-sku4101`
4. `google,tarkin`

These are **candidate match keys**, not proof that the current PRESIDENTIOS FIT contains any of them. The FIT still needs inspection for its `/configurations`, `default`, and each configuration's kernel/FDT/ramdisk references. The active firmware's accepted FIT format and external USB boot path also remain unverified.

A helper script prints this priority list:

```sh
python3 scripts/report-tarkin-fit-match.py --board-id 3 --sku-id 4101
```

## Acceptance gates still open

- Confirm the actual FIT contains an appropriate matching configuration (or a deliberate, verified default).
- Confirm referenced kernel, FDT and optional ramdisk nodes and load constraints.
- Confirm the exact board DTB is appropriate for board revision 3 / SKU 4101; do not infer this from another SKU's DTS.
- Verify the firmware's external USB boot acceptance and Depthcharge handoff on the exact CM1406.
- Only after these checks, create and validate a whole-disk USB image.

**Safety boundary:** do not flash firmware or write experimental images to internal eMMC. A successful build or compatible-string report is not a boot test.
