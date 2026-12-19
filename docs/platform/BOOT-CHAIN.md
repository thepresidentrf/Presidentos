# Chromebook boot chain — PRESIDENTOS

**Status:** source research and CI packaging validation; no device boot test and no bootable USB image.

## Platform boundary

PRESIDENTOS targets an ASUS Tarkin / Google Skywalker Chromebook on MediaTek MT8189. It is not a generic ARM64 PC with UEFI. The firmware handoff, FIT contents, board matching, kernel command line, and verified-boot policy are platform-specific.

## What upstream sources establish

- The Linux kernel Chromebook boot-flow documentation says modern device-tree Chromebooks using Depthcharge generally expect an OS FIT image containing the kernel and device trees. Depthcharge chooses a DTB using board name, revision, and SKU.
- The upstream Depthcharge Skywalker board defconfig selects `CONFIG_KERNEL_FIT=y` and sets `CONFIG_KERNEL_FIT_FDT_ADDR=0xF0000000`. These values describe that upstream board build; they are not instructions to load or flash anything on this Chromebook.
- Upstream Depthcharge has a Tarkin variant configuration. The inspected `configs/config.tarkin` sets `CONFIG_VARIANT_NAME="tarkin"` and the MKBP keymatrix V3.0 option. It does not, by itself, specify a complete external-OS boot contract.
- The upstream Tarkin board-support commit's stated test was PDC firmware-update validation, not booting a third-party Linux FIT or a USB-rooted OS.

## What PRESIDENTOS CI has built

- ARM64 Linux `Image`, Tarkin DTB and modules archive.
- ARM64 initramfs with a conservative removable-USB root discovery path.
- Debian ARM64 + XFCE root filesystem archive.
- A separate 4 GiB ext4 root filesystem image.
- A host-side candidate bundle with provenance and checksums.

All CI outputs are build artifacts. The candidate manifest intentionally says `bootable=false`, `deployable=false`, and `depthcharge_handoff=unverified`.

## Remaining technical blockers

1. **Exact FIT selection:** the Depthcharge board family is Skywalker and Tarkin is a variant. The Linux DTB identifies itself as `google,tarkin`. The precise runtime compatible-match list and the matching FIT configuration for the exact device revision/SKU have not been proven. Do not guess a FIT `compatible`, configuration name, load address, or entry point.
2. **Firmware acceptance:** no read-only inventory has established which firmware path and external-boot policy are active on the user's exact unit. CI cannot determine that.
3. **Kernel command line:** the final command line and handoff contract are unresolved. The initramfs can default to `root=auto-usb`, but no verified firmware-to-kernel path currently supplies or validates the complete boot configuration.
4. **USB hardware support:** the initial submitted Tarkin/Skywalker Linux board series explicitly does not include USB controller enablement. Enabling generic xHCI/MediaTek xHCI/storage symbols in a kernel config is not proof that the Chromebook's USB controller, PHY, clocks, regulators, interrupts, and Type-C port are described and operational in this DTB.
5. **Root image versus whole-disk image:** the ext4 artifact is a root filesystem partition image, not a partitioned USB disk image and not a ChromeOS kernel partition. No disk layout is inferred until the external boot contract is known.
6. **Independent review:** a board-specific boot design and a non-destructive test plan must be reviewed before any device test.

## Safe work that can continue without access to the Chromebook

- Re-run source, kernel, initramfs, rootfs and artifact-integrity tests in CI.
- Add host-side FIT structural tests only after the exact Tarkin matching metadata is established from source.
- Validate the ext4 image and initramfs against disposable loopback/test fixtures.
- Keep all artifacts explicitly non-deployable while board matching, firmware acceptance, and USB host support remain unresolved.

## Information needed only for a later hardware-compatibility decision

The exact board model/revision/SKU and a read-only record of the currently active firmware's supported external-boot path are needed to prove that the correct Tarkin variant and boot route have been selected. Do not send passwords, serial numbers, or other personal identifiers.

## Safety boundary

Routine development and CI must not write Chromebook firmware or internal storage. Firmware replacement, verified-boot bypass, and bootloader flashing are outside this work. No physical-device test is authorized by a successful CI build.
