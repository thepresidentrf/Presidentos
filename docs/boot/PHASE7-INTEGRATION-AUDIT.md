# PRESIDENTOS Phase 7 — integrated ARM64 handoff bundle

## Goal

Produce one reproducible, inspectable host-side bundle that brings together the
previously built PRESIDENTOS ARM64 kernel, Tarkin device tree, initramfs, Debian
root filesystem, and kernel modules. Validate their identities and internal
consistency without claiming that the bundle is bootable on the Chromebook.

## Starting evidence

- Phase 5 has produced a compile-validation bundle with the kernel Image, Tarkin
  DTB, modules archive, Debian rootfs archive, and a non-deployable Depthcharge
  compile-validation ELF.
- Phase 6 has produced a standalone ARM64 initramfs CI artifact. Its build job
  and repository checks passed on 2026-12-17.
- The initramfs is a generic ARM64 prototype. Its root device and the exact
  Tarkin boot handoff are unresolved.

## Scope

1. Define a versioned Phase 7 bundle layout and machine-readable manifest.
2. Assemble the independently versioned Phase 5 and Phase 6 artifacts into a
   clean staging directory, preserving their source run IDs and commit SHAs.
3. Verify SHA-256 digests, archive formats, architecture markers, required
   files, and manifest-to-file consistency.
4. Inspect the initramfs contents and confirm its early-userspace entry point
   and required BusyBox applets are present.
5. Add positive and negative host-side tests, including missing files,
   checksum mismatch, wrong architecture, malformed archive, and unresolved
   platform metadata.
6. Publish the resulting bundle as a CI artifact for inspection.

## Required bundle contents

- `kernel/Image`
- `kernel/mt8189-skywalker-tarkin.dtb`
- `kernel/modules-root.tar.gz`
- `initramfs/initramfs-arm64.cpio.gz`
- `rootfs/rootfs-arm64.tar.gz`
- `manifest.json`
- `SHA256SUMS`
- `PHASE7-STATUS.txt`

The manifest must record the source commit and CI run for each input, the
architecture, artifact sizes and SHA-256 digests, and explicit unresolved
platform fields. Unknown board-specific values must remain null or marked
unverified; they must never be guessed.

## Safety and platform constraints

- Host-side build, inspection, and read-only validation only.
- No firmware generation or replacement, no flashing, no boot-ROM changes,
  no verified-boot changes, and no writes to Chromebook storage.
- The Depthcharge compile-validation ELF is not a deployable bootloader and
  must not be included as if it were one.
- The generic initramfs does not prove a Tarkin root-device configuration.
- Do not create a flashable FIT or Chromebook image in this phase.
- Do not claim bootability or hardware compatibility from CI success.

## Acceptance criteria

- [ ] Phase 5 and Phase 6 inputs are fetched reproducibly and pinned to exact
      source run IDs and commit SHAs.
- [ ] The integrated bundle is assembled without modifying source artifacts.
- [ ] Every file is covered by a SHA-256 manifest and independently rechecked.
- [ ] Initramfs contents and required applets are inspected.
- [ ] Positive and negative tests pass in CI.
- [ ] CI publishes the integrated bundle and a human-readable status report.

## Explicit blockers beyond Phase 7

The exact Tarkin board/revision/SKU match, firmware/Depthcharge configuration,
FIT metadata, kernel command line, and verified root-device source remain
unresolved. These require authoritative device-specific evidence and separate
review before any hardware boot planning. Phase 7 does not resolve them by
guesswork.
