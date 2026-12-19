# Chromebook boot chain — PRESIDENTOS

**Status:** architecture research; no boot image has been produced or tested.

## Why this is Chromebook-specific

PRESIDENTOS targets an ASUS Tarkin / Google Skywalker Chromebook on MediaTek MT8189. It must not be treated as a generic ARM64 PC with a conventional UEFI installer. The boot path, image container, board identity, device tree selection, and verified-boot policy are platform-specific.

## Documented Depthcharge model

The Linux kernel's Chromebook boot-flow documentation describes this model for modern device-tree Chromebooks:

1. The platform firmware starts the Chromebook bootloader (commonly Depthcharge).
2. Depthcharge expects the OS to be packaged as a FIT image containing an OS image and one or more device trees.
3. Depthcharge selects the device tree using board name, board revision, and SKU information.
4. The selected device tree is handed to the operating system with the kernel.

This is a general documented Chromebook model. It is not, by itself, proof of the active boot configuration, FIT requirements, partition layout, or verified-boot behavior on this particular CM1406 unit.

## Tarkin-specific upstream evidence

The public ChromiumOS Depthcharge history contains a Tarkin board-support change in the Skywalker board family:

- Commit: `f86b6d9dd3aba80633eacccbf99e08752fa7ea45`
- Change: `skywalker: Add tarkin board support with RT5452 firmware`
- Files added: `configs/config.tarkin` and `src/board/skywalker/tarkin.c`.
- The commit's stated test concerns PDC firmware update; it does not claim that a third-party Linux FIT or USB-rooted OS boots successfully.

The Skywalker baseboard configuration exposes a FIT kernel-format selection and board-specific FDT load address. This is useful evidence for the *shape* of the Depthcharge build configuration, but it does not establish that PRESIDENTOS's current compile-validation ELF is a valid firmware payload or that a stock device will accept an arbitrary external kernel image.

The PRESIDENTOS Phase 4 build currently compiles and links Depthcharge for ARM64. It does not produce a Coreboot firmware image, a signed ChromeOS kernel partition, or a deployable payload. The generated static FW_CONFIG header is only one build input; it is not the complete firmware configuration.

## PRESIDENTOS design requirements

- Keep the kernel, device tree, initramfs, and root filesystem as separately versioned build inputs.
- Record the exact source revision and configuration for every generated artifact.
- Treat board/revision/SKU matching as a release-blocking check; never guess a device-tree match.
- Keep the root filesystem design independent from the Chromebook boot container.
- Use Debian ARM64 as the userspace/package base only; do not assume a stock Debian image is directly bootable.
- Do not create or install a custom firmware payload as part of normal development.
- Do not write test images to internal storage or alter boot firmware during research/build milestones.

## Known implementation gaps

1. **Board identity:** the upstream Depthcharge board family is Skywalker with a Tarkin variant, while the Linux DTB identifies the board as `google,tarkin`. The exact FIT compatible matching path must be traced in the pinned Depthcharge source; do not assume the generic match list automatically selects this DTB.
2. **FIT packaging:** a valid FIT structure can be assembled on the host, but the exact image contents, configuration names, load/entry metadata, and ChromeOS kernel-partition wrapper must be established from the matching board implementation.
3. **Verified boot:** acceptance policy and external-boot behavior for the exact device/SKU are not verified. No signing key, verified-boot bypass, or firmware modification is assumed.
4. **USB root:** the current initramfs requires an explicit `root=/dev/...` argument and only waits for that exact block device. It does not discover a USB root by UUID/label.
5. **Early USB drivers:** the current minimal kernel config fragment only selects the MediaTek architecture, modules, and device tree. It does not explicitly assert that the Tarkin USB host controller and USB mass-storage stack are built in or available to the initramfs.
6. **Board support maturity:** the initial Tarkin Linux device-tree series is a submitted integration baseline, not proof of complete display, GPU, audio, USB, or peripheral support.

## Unknowns to resolve before any hardware boot test

| Question | Current status | Evidence required |
|---|---|---|
| Exact Depthcharge version/configuration on this unit | Upstream Skywalker/Tarkin source exists; active device configuration not inventoried | Exact pinned board source and read-only device identity |
| FIT contents and metadata | FIT is the documented model; Tarkin-specific package contract incomplete | Matching Tarkin board code, FIT configuration and kernel packaging rules |
| Board name, revision, SKU values | Not recorded for the unit | Authoritative device metadata; no guessed values |
| Verified-boot acceptance constraints | Unknown | Official platform documentation and approved test plan |
| Kernel command line and handoff details | Not established | Board-specific source/configuration |
| Device-tree selection for CM1406 SKU | Must be verified | Match actual unit identifiers to Depthcharge FIT selection rules |
| USB controller and mass-storage availability | Not proven in current build config | Kernel config audit, DTB dependency audit and initramfs test |
| USB root identifier | Unresolved | Stable, verified partition identity and early-userspace implementation |

## Milestones

1. **Research:** collect authoritative Tarkin/Depthcharge references and list unknowns.
2. **Reproducible build:** build kernel and DTB artifacts in CI without touching a device.
3. **Packaging validation:** inspect FIT structure and metadata in CI; validate board matching statically.
4. **USB root handoff:** ensure required host/storage drivers are available before root mount; test discovery and timeout handling in a host-side harness.
5. **Hardware validation planning:** document a non-destructive, approved test procedure before considering any device test.

No milestone is complete merely because compilation succeeds. A successful CI build does not prove that the Chromebook will accept or boot the result.

## References

- Linux kernel documentation, *Chromebook Boot Flow*: https://docs.kernel.org/arch/arm/google/chromebook-boot-flow.html
- ChromiumOS Depthcharge Tarkin support commit: https://chromium.googlesource.com/chromiumos/platform/depthcharge/+/f86b6d9dd3aba80633eacccbf99e08752fa7ea45
- ChromiumOS Depthcharge Skywalker defconfig: https://chromium.googlesource.com/chromiumos/platform/depthcharge/+/refs/heads/firmware-ec-R136-16238.2.B/board/skywalker/defconfig
- Linux kernel Tarkin v2 device-tree series (11 December 2026): https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03@gmail.com/T/

## Safety boundary

Routine development and CI must not write Chromebook firmware or internal storage. Firmware replacement, verified-boot bypass and bootloader flashing are outside this readiness work. A physical-device test is out of scope until the boot contract is complete and independently reviewed.
