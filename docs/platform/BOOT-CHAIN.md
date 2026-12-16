# Chromebook boot chain — PRESIDENTOS

**Status:** architecture research; no boot image has been produced or tested.

## Why this is Chromebook-specific

PRESIDENTOS targets an ASUS Tarkin / Google Skywalker Chromebook on MediaTek MT8189. It must not be treated as a generic ARM64 PC with a conventional UEFI installer. The boot path, image container, board identity, device tree selection, and verified-boot policy are platform-specific.

## Documented Depthcharge model

The Linux kernel's Chromebook boot-flow documentation describes this model for modern device-tree Chromebooks:

1. The platform firmware starts the Chromebook bootloader (commonly Depthcharge).
2. Depthcharge expects a FIT image containing an operating-system image and one or more device trees.
3. Depthcharge selects the device tree using board name, board revision, and SKU information.
4. The selected device tree is handed to the operating system with the kernel.

This is a general documented Chromebook model. It is **not yet proof** of the exact active boot configuration, FIT requirements, partition layout, or verified-boot behavior on this particular CM1406 unit.

## PRESIDENTOS design requirements

- Keep the kernel, device tree, initramfs, and root filesystem as separately versioned build inputs.
- Record the exact source revision and configuration for every generated artifact.
- Treat the board/revision/SKU match as a release-blocking check; never guess a device-tree match.
- Keep the root filesystem design independent from the Chromebook boot container.
- Use Debian ARM64 as the userspace/package base only; do not assume a stock Debian image is directly bootable.
- Do not create or install a custom firmware payload as part of normal development.
- Do not write test images to internal storage or alter boot firmware during research/build milestones.

## Unknowns to resolve before any hardware boot test

| Question | Current status | Evidence required |
|---|---|---|
| Exact Depthcharge version/configuration on this unit | Unknown | Read-only, device-specific inventory or authoritative board source |
| Expected FIT contents and metadata | General model documented; Tarkin specifics unknown | Tarkin board configuration and matching kernel packaging rules |
| Board name, revision, SKU values | Not yet recorded | Authoritative device metadata; no guessed values |
| Verified-boot acceptance constraints | Unknown | Official platform documentation and a safe, approved test plan |
| Kernel command line and handoff details | Unknown | Board-specific source/configuration |
| Device-tree selection for CM1406 SKU | Must be verified | Match actual unit identifiers to DT compatible and SKU rules |

## Milestones

1. **Research:** collect authoritative Tarkin/Depthcharge references and list unknowns.
2. **Reproducible build:** build kernel and DTB artifacts in CI without touching a device.
3. **Packaging validation:** inspect FIT structure and metadata in CI; validate board matching statically.
4. **Hardware validation planning:** document a non-destructive, approved test procedure before considering any device test.

No milestone is complete merely because compilation succeeds. A successful CI build does not prove that the Chromebook will accept or boot the result.

## References

- Linux kernel documentation, *Chromebook Boot Flow*: https://docs.kernel.org/arch/arm/google/chromebook-boot-flow.html
- Depthcharge source repository: https://chromium.googlesource.com/chromiumos/platform/depthcharge/
- Linux kernel Tarkin v2 device-tree series (11 December 2026): https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
