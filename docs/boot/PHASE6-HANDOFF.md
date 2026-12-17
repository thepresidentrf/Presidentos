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
   required rootfs identity markers and initramfs archive-format signature.
   Validation must reject missing or ambiguous rootfs identifiers rather than
   guessing a partition or device path.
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

The initial ARM64 initramfs builder is now present:

- `initramfs/init` is the early-userspace entry point. It mounts devtmpfs,
  proc, and sysfs, then accepts only an explicit `root=/dev/...` device
  supplied on the kernel command line. It waits briefly for that exact block
  device, mounts it, checks for `/sbin/init`, and hands off with BusyBox
  `switch_root`. It never scans for or guesses a root partition.
- `scripts/build-initramfs-arm64.sh` packages that script with a statically
  linked AArch64 BusyBox into a gzip-compressed cpio-newc archive. It rejects
  non-AArch64 or dynamically linked BusyBox binaries and refuses to overwrite
  an existing output directory.
- The repository CI downloads Debian's ARM64 `busybox-static` package,
  builds the archive, and publishes it as a separate inspection artifact.

This is a generic ARM64 early-userspace prototype, not yet a Tarkin-validated
boot configuration. The actual root device must remain unset until verified
board-specific evidence is available.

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
boot test. It does not inspect or prove the behavior of an early-userspace
\`/init\` program. The Phase 5 bundle still has no real initramfs artifact.

## Acceptance criteria

- [x] Document the initramfs-to-rootfs contract and unresolved platform inputs.
- [x] Implement the deterministic manifest format with SHA-256 identities.
- [x] Implement read-only host validation of artifact identities and archive structure.
- [x] Add positive and negative fixtures for valid bundles, missing files,
      checksum mismatch, wrong architecture, unresolved root-device metadata,
      and rootfs archive path traversal.
- [ ] Run final repository checks and preserve their CI result.\n- [ ] Build and inspect the first ARM64 initramfs CI artifact; confirm its contents and required BusyBox applets.
- [x] Update the phase status from observed test results.

## Explicit non-goals and safety boundary

This phase does not generate Coreboot firmware, replace Depthcharge, create a
flashable FIT or Chromebook image, alter verified-boot settings, flash firmware,
or write to internal storage. Do not install or test the compile-validation
bundle on the Chromebook. Hardware validation is out of scope until the real
Tarkin firmware configuration, board matching, and boot-chain contract have
been independently established and reviewed.

## Status

**HOST-SIDE PHASE 6 IMPLEMENTATION COMPLETE; FINAL CI RUN PENDING.** The
manifest, read-only validator, archive safety checks, and positive/negative
test fixtures are implemented. Completion applies only to the reproducible
host-side validation scope. The Phase 5 bundle still lacks a real initramfs,
and the Tarkin root-device source, FIT metadata, Depthcharge arguments, and
board/SKU matching remain unresolved. No bootability or hardware compatibility
is claimed. These platform-specific items are release blockers for any later
boot-integration milestone, not items that can safely be guessed in this phase.
