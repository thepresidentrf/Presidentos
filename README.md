# PRESIDENTOS

PRESIDENTOS is an experimental operating-system project targeting the ASUS Tarkin Chromebook (Google Skywalker / MediaTek MT8189).

> **Current status:** Phase 7 host-side ARM64 integration bundle is assembled and validated in CI. It contains the ARM64 Linux kernel, Tarkin DTB, modules, initramfs and Debian ARM64 rootfs. **It is not a Chromebook boot image: no deployable bootloader, complete board boot chain, USB boot image, or successful hardware boot is available.**

## Platform

- Target: ASUS Tarkin / Google Skywalker / MediaTek MT8189.
- Userspace: Debian 13 ARM64.
- Kernel: Linux ARM64 with the Tarkin device tree.
- Boot: Chromebook-specific Coreboot/Depthcharge/vboot integration. A generic PC/UEFI image is not suitable.

## Implemented foundation

- The rootfs builder creates minimal and XFCE Debian ARM64 root filesystems.
- First Config provides local first-boot locale, keyboard, hostname and user setup. Passwords are passed directly to chpasswd, never stored in project files or remote logs.
- ARM64 Linux kernel, modules and Tarkin MT8189 DTB compile-validation jobs are defined in CI.
- Phase 4 generates static_fw_config.h with Coreboot's pinned sconfig utility from the upstream Skywalker mainboard devicetree. This is a generated header, **not** a Coreboot firmware image or deployable bootloader.
- Phase 5 assembles traceable kernel/rootfs/Depthcharge compile-validation artifacts.
- Phase 6 builds the ARM64 initramfs and rootfs profiles.
- Phase 7 assembles and verifies the host-side integration bundle, including source provenance, archive integrity, DTB header, ARM64 kernel magic and SHA-256 inventory.

## Boot-readiness boundary

The Phase 7 manifest explicitly records bootable=false, deployable=false, root_device=null, kernel_command_line=null, fit_metadata=null, depthcharge_configuration=null and verified_boot_contract=unverified.

The remaining work is a reviewed, board-specific boot contract across the Chromebook firmware/Depthcharge handoff, kernel entry, DTB, initramfs and USB-backed root filesystem. Root-device discovery and the kernel command line must be designed and tested in a non-device environment first. A successful compile or archive validation is not proof that the Chromebook can boot it.

See the build guide, Phase 4/5 notes and docs/boot/USB-BOOT-READINESS.md.

## Project principles

- Keep implementation work on dev/rebuild-from-zero; keep main untouched.
- Keep firmware development isolated from routine rootfs/kernel development.
- Never write to Chromebook firmware or internal storage as part of routine CI.
- Pin and document upstream components and respect their licenses.
- Do not claim boot success until it is tested on the actual target through a separately reviewed test plan.

PRESIDENTOS is experimental and is not currently a bootable or installable Chromebook operating system. Do not write the Phase 7 bundle to a USB device as though it were a boot image.
