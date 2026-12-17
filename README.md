# PRESIDENTOS

PRESIDENTOS is an experimental operating-system project whose first non-negotiable target is the ASUS Tarkin Chromebook (Google Skywalker / MediaTek MT8189).

> **Status:** ARM64 compile-validation and integration bundle completed in CI. Debian ARM64 rootfs profiles, the Tarkin kernel/DTB build, and a Depthcharge compile-validation artifact have been generated. **No complete Chromebook boot image, deployable bootloader, or successful hardware boot is claimed.**

## Non-negotiable goals

- PRESIDENTOS must be engineered for the target Chromebook hardware; generic ARM64 compatibility is not enough.
- All source code, documentation, decisions, and build definitions live in this GitHub repository.
- Keep `main` untouched during this rebuild; implementation work stays on `dev/rebuild-from-zero`.

## Initial platform decisions

- **Target:** ASUS Tarkin / Google Skywalker / MediaTek MT8189.
- **Userspace:** Debian ARM64 (see [ADR 0002](docs/decisions/0002-base-userspace.md)).
- **Kernel:** Linux (see [ADR 0001](docs/decisions/0001-linux-kernel.md)).
- **Boot:** Chromebook-specific integration. Do not assume a generic PC/UEFI boot path or a stock Debian image will boot on Tarkin.

Debian is the userspace and package foundation; it is not a claim that Debian's stock kernel or installer supports this Chromebook out of the box.

## Implemented foundation

- `scripts/build-rootfs.sh` creates minimal and XFCE Debian ARM64 root filesystems.
- `system/first-config/` contains the first-boot systemd service and local setup program.
- First Config collects language, time zone, keyboard layout, hostname and a local user account.
- Password policy is enforced before account creation; credentials are passed directly to `chpasswd` and are not written to project files or sent to a remote server.
- `system/identity/` defines PRESIDENTOS release metadata and the console banner.
- `system/wallpaper/` and `system/desktop/` define desktop branding and wallpaper setup.
- `scripts/validate-rootfs.sh` performs read-only structural checks on a generated root filesystem.
- `scripts/audit-kernel-tree.sh` checks whether a Linux source tree contains expected MT8189/Tarkin device-tree files.
- `scripts/collect-device-baseline.sh` collects a privacy-conscious, read-only hardware inventory.
- `scripts/presidentos-healthcheck.sh` provides a read-only system diagnostic without reporting serial numbers or MAC addresses.
- ARM64 Linux kernel, modules, and Tarkin DTB compile-validation jobs are defined in CI.
- Depthcharge ARM64 compile/link validation is present, but its artifact uses a synthetic firmware-configuration placeholder and is **not deployable**.
- `scripts/assemble-phase5.sh` assembles a traceable Phase 5 compile-validation bundle with SHA-256 checksums.
- `tests/` contains automated validation tests.

See [the build guide](docs/BUILDING.md) and [the Phase 5 integration notes](docs/boot/PHASE5-INTEGRATION.md) for limitations.

## Hardware validation

Track each feature separately: boot handoff, storage, display, graphics, keyboard, touchpad, Wi-Fi, Bluetooth, audio, camera, USB/USB-C, battery, suspend, and power management.

A successful compilation is not proof of hardware compatibility. Do not claim PRESIDENTOS boots until it has been tested on the actual target Chromebook through a separately reviewed and safe test plan.

## Project principles

- Build incrementally, with documented decisions and reproducible steps.
- Keep user accounts, passwords, and personal configuration local to the device.
- Never store passwords in plaintext; use standard protected operating-system credential mechanisms.
- Keep firmware development isolated. Routine development must not write firmware or overwrite device storage.
- Pin and document third-party components and respect their licenses and upstream provenance.
- Test each subsystem before integration.

## Repository layout

- `docs/` — architecture, decisions, platform research, and build documentation.
- `scripts/` — safe development, diagnostics and build helpers.
- `system/first-config/` — first-boot locale, account, hostname, and network setup.
- `system/desktop/` — desktop session and branding setup.
- `tests/` — automated validation and regression tests.
- `kernel/` and `boot/` — kernel and boot-component build definitions.

## Current milestone

**M3 — ARM64 compile-validation integration (Phase 5 complete)**

- [x] Build minimal and XFCE Debian ARM64 rootfs artifacts in CI.
- [x] Build the ARM64 Linux kernel, modules, and Tarkin MT8189 DTB in CI.
- [x] Compile/link the ARM64 Depthcharge source for validation.
- [x] Assemble the Phase 5 integration bundle and generate SHA-256 checksums.
- [x] Run the corrected Phase 5 workflow successfully on `dev/rebuild-from-zero`.
- [ ] Replace the synthetic Depthcharge firmware-configuration placeholder with a real, reviewed Tarkin configuration from authoritative board sources.
- [ ] Establish and validate the board-specific boot-chain contract; no boot container or firmware payload is currently claimed.
- [ ] Validate essential peripherals on the actual Chromebook only after a separately reviewed safe test plan.

**Phase 6 — host-side initramfs/rootfs handoff validation (implementation complete; final CI pending)**

The deterministic SHA-256 handoff manifest, read-only artifact/archive validator, archive path-safety checks, and positive/negative test fixtures are implemented on `dev/rebuild-from-zero`. This closes the host-side validation scope only. The Phase 5 bundle still lacks a real initramfs, and Tarkin-specific root-device metadata, FIT details, Depthcharge arguments, and board/SKU matching remain unresolved. No bootability or hardware support is claimed. See [the Phase 6 handoff record](docs/boot/PHASE6-HANDOFF.md).

## Disclaimer

PRESIDENTOS is experimental, not a production operating system. Phase 5 outputs are compile-validation artifacts only. They are not bootable or installable and must not be flashed or used for device testing.
