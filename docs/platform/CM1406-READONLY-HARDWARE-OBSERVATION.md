# CM1406 read-only hardware observations

**Observed:** 2026-12-21, on the user's ASUS Chromebook CM1406 / Tarkin, from the ChromeOS shell.
**Scope:** read-only enumeration only. No firmware, internal storage, or USB contents were changed.

## USB host and storage enumeration

The ChromeOS kernel reports USB root hubs driven by `xhci-mtk`. The SanDisk Cruzer was enumerated as:

- USB ID: `0781:5530`
- Interface class: `Mass Storage`
- Driver: `usb-storage`
- Negotiated link: `480M` (USB 2.0)
- Linux block device: `/dev/sdb`
- Capacity reported by sysfs: `31,301,631` 512-byte sectors (about 14.9 GiB)
- Model: `SanDisk Cruzer`
- `/sys/block/sdb/ro`: `0`
- ChromeOS mountpoint reported by `lsblk`: `/media/removable/ARMBIAN`

The output of `lsusb -t` shows the device below a Realtek hub on an `xhci-mtk` root hub. This proves that the running ChromeOS kernel can enumerate this particular stick through the connected USB path and bind the USB mass-storage driver.

## Important limits

- This is evidence for ChromeOS USB host operation, **not** proof that the PRESIDENTIOS kernel's Tarkin device tree routes and powers the same physical port correctly.
- The observed `/dev/sdb` had no `/dev/sdb1` partition node in the supplied `ls -l /dev/sdb*` and `/proc/partitions` output, despite the mountpoint shown by `lsblk`. The current on-stick partition/filesystem layout is therefore not established by this capture.
- The attempt to query `crossystem dev_boot_usb` did not return the requested setting. It produced flashrom probe errors ending in `/dev/mem: Permission denied`; no firmware value can be inferred from that output.
- No active firmware FIT contents, runtime board ID/SKU ID, accepted external boot path, or final firmware-to-kernel command line have been established.

## Current decision

The hardware observation upgrades the USB evidence to **ChromeOS-host-tested for this SanDisk device/path**. It does not change the overall PRESIDENTIOS decision: **NOT BOOTABLE / NOT DEPLOYABLE** until the Tarkin-specific Linux USB port path and the exact Depthcharge/FIT/external-boot contract are verified. Do not write the current candidate or rootfs artifact to the stick as a boot image.
