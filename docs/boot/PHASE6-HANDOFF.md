# PRESIDENTOS Phase 6 — initramfs and rootfs handoff validation

## Goal

Define and validate the Linux-side handoff between the ARM64 kernel, an initramfs,
and the Debian ARM64 root filesystem. This phase is limited to reproducible
build-time and host-side tests. It does not create a bootable Chromebook image
or exercise the device boot chain.

## Starting point

Phase 5 produced a compile-validation bundle containing the ARM64 kernel,
Tarkin DTB, modules archive, Debian rootfs archive, and a Depthcharge
compile-validation ELF. The Depthcharge artifact still uses a synthetic
firmware-configuration placeholder and is not deployable.

## Scope

1. Specify the initramfs responsibilities and the boundary between early userspace
   and the final Debian root filesystem.
2. Define a machine-readable handoff manifest recording architecture, kernel
   artifact, DTB identity, initramfs format, rootfs archive identity, and checksums.
3. Add host-side validation for archive structure, manifest consistency, and
   required early-userspace components. Validation must reject missing or
   ambiguous rootfs identifiers rather than guessing a partition or device path.
4. Exercise positive and negative fixtures in automated tests.
5. Keep all generated outputs as CI artifacts for inspection; do not write to
   block devices, firmware regions, or Chromebook internal storage.

## Handoff design constraints

- Target architecture is AArch64/ARM64.
- Kernel, DTB, initramfs, and rootfs remain separately identified inputs.
- The initramfs may perform only early discovery and handoff preparation; it
  must not embed user credentials or create the permanent user account.
- The final root filesystem remains the Debian ARM64 rootfs produced by the
  existing builder.
- Root device discovery must be driven by explicit, verified metadata. No
  guessed partition numbers, UUIDs, board SKU, or kernel command line are allowed.
- The actual Tarkin boot container, FIT metadata, Depthcharge handoff arguments,
  and root-device source remain unresolved until authoritative board-specific
  evidence is available.
- A successful host-side archive or manifest check is not a boot test.

## Initial implementation

The first host-side tool is `scripts/phase6_handoff.py`. It supports:

- `create`: calculate SHA-256 and size metadata for the kernel Image, Tarkin
  DTB, gzip-compressed cpio-newc initramfs, and Debian rootfs archive.
- `validate`: verify the manifest, artifact identities, rootfs archive markers,
  and initramfs gzip/cpio-newc signature without extracting or modifying the bundle.
- Explicit root-device source, identifier, and a verified flag are mandatory.
  The tool refuses to invent these values.

The Phase 5 bundle does not currently contain an initramfs. The tool therefore
requires a separately supplied initramfs and verified root-device metadata; it
does not create either one or pretend that the unresolved platform details are
known. The cpio check is a format-signature check, not a functional initramfs
boot test.

## Acceptance criteria

- [ ] Document the initramfs-to-rootfs contract and unresolved platform inputs.
- [x] Implement the initial deterministic manifest format with SHA-256 identities (pending CI validation).
- [x] Implement initial read-only host validation of the handoff bundle (pending CI validation).
- [ ] Add tests for valid bundles, missing files, checksum mismatch, wrong
      architecture, and unresolved root-device metadata.
- [ ] Run repository checks and preserve their CI result.
- [ ] Update the phase status only from observed test results.

## Explicit non-goals and safety boundary

This phase does not generate Coreboot firmware, replace Depthcharge, create a
flashable FIT or Chromebook image, alter verified-boot settings, flash firmware,
or write to internal storage. Do not install or test the compile-validation
bundle on the Chromebook. Hardware validation is out of scope until the real
Tarkin firmware configuration, board matching, and boot-chain contract have
been independently established and reviewed.

## Status

**PLANNED / IMPLEMENTATION NOT YET VALIDATED.** Phase 6 begins with the
handoff contract and host-side validation work. No bootability or hardware
compatibility is claimed.
