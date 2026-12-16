# PRESIDENTOS

PRESIDENTOS is an experimental operating-system project whose first non-negotiable target is the ASUS Tarkin Chromebook (Google Skywalker / MediaTek MT8189).

> **Status:** early implementation. The Debian ARM64 root-filesystem builder and local first-boot setup are in the repository. No complete Chromebook boot image or working hardware support is claimed yet.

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

- `scripts/build-rootfs.sh` creates a minimal Debian ARM64 root filesystem using mmdebstrap.
- `system/first-config/` contains the first-boot systemd service and local setup program.
- `system/identity/` defines PRESIDENTOS release metadata and the console banner.
- `scripts/validate-rootfs.sh` performs read-only structural checks on a generated root filesystem.\n- `system/wallpaper/` defines the default Élysée wallpaper and its source attribution.\n- `scripts/audit-kernel-tree.sh` checks whether a Linux source tree contains the expected MT8189/Tarkin device-tree files.
- First Config collects language, time zone, keyboard layout, hostname and a local user account.
- The password is entered locally and passed to `chpasswd`; it is not written to project files or sent to a remote server.
- `tests/` contains automated validation tests.
- GitHub Actions checks shell syntax, Python syntax, project files and unit tests. A manual workflow-dispatch build is defined for the ARM64 root filesystem.

See [the build guide](docs/BUILDING.md) for requirements and limitations.

## Hardware validation

Track each feature separately: boot handoff, storage, display, graphics, keyboard, touchpad, Wi-Fi, Bluetooth, audio, camera, USB/USB-C, battery, suspend, and power management.

A successful compilation is not proof of hardware compatibility. Do not claim PRESIDENTOS boots until it has been tested on the actual target Chromebook.

## Project principles

- Build incrementally, with documented decisions and reproducible steps.
- Keep user accounts, passwords, and personal configuration local to the device.
- Never store passwords in plaintext; use standard protected operating-system credential mechanisms.
- Keep firmware development isolated. Routine development must not write firmware or overwrite device storage.
- Pin and document third-party components and respect their licenses and upstream provenance.
- Test each subsystem before integration.

## Repository layout

- `docs/` — architecture, decisions, platform research, and build documentation.
- `scripts/` — safe development and build helpers.
- `system/first-config/` — first-boot locale, account, hostname, and network setup.
- `tests/` — automated tests and validation.
- `kernel/`, `boot/`, `desktop/`, `network/`, and `installer/` — future subsystem directories, to be added with their first implementation files.

## Current milestone

**M2 — First userspace implementation**

- [x] Establish the clean development branch and project architecture.
- [x] Record Linux as the kernel choice and Debian ARM64 as the userspace foundation.
- [x] Add the ARM64 root-filesystem build script.
- [x] Add local first-boot account and locale configuration.
- [x] Add Python and shell validation in GitHub Actions.
- [ ] Run and verify the ARM64 root-filesystem build artifact.
- [x] Add a read-only structural validator for the generated root filesystem.
- [ ] Pin the exact MT8189/Tarkin kernel source and patch dependencies.
- [ ] Implement Chromebook-specific kernel/DTB packaging after boot requirements are verified.
- [ ] Validate essential peripherals on the actual Chromebook.

## Disclaimer

PRESIDENTOS is experimental, not a production operating system. Early code and documentation are subject to change.
