# PRESIDENTOS

PRESIDENTOS is an experimental operating-system project whose first non-negotiable target is the ASUS Tarkin Chromebook (Google Skywalker / MediaTek MT8189).

> **Status:** early design and platform research. No bootable image or working hardware support is claimed yet.

## Non-negotiable goals

- PRESIDENTOS must be engineered for the target Chromebook hardware; generic ARM64 compatibility is not enough.
- All source code, documentation, decisions, and build definitions live in this GitHub repository.
- Keep `main` stable and develop on dedicated branches.

## Initial platform decisions

- **Target:** ASUS Tarkin / Google Skywalker / MediaTek MT8189.
- **Userspace:** Debian ARM64 (see [ADR 0002](docs/decisions/0002-base-userspace.md)).
- **Kernel:** Linux (see [ADR 0001](docs/decisions/0001-linux-kernel.md)).
- **Boot:** Chromebook-specific integration. Do not assume a generic PC/UEFI boot path or a stock Debian image will boot on Tarkin.

Debian is the userspace and package foundation; it is not a claim that Debian's stock kernel or installer supports this Chromebook out of the box.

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
- [Device baseline](docs/platform/DEVICE-BASELINE.md) — reported CM1406 platform details and missing hardware identifiers.
- [Tarkin platform research](docs/platform/TARKIN.md) — board identity and hardware acceptance matrix.
- [MT8189 upstream tracker](docs/platform/MT8189-UPSTREAM.md) — kernel patch dependencies and support status.
- `boot/` — boot-chain integration and platform configuration.
- `kernel/` — kernel configuration and integration.
- `core/` — core services and shared interfaces.
- `drivers/` — PRESIDENTOS-owned driver integration.
- `first-config/` — first-boot locale, account, hostname, and network setup.
- `desktop/` — graphical session and user interface.
- `network/` — network configuration and services.
- `installer/` — installation and image assembly tooling.
- `tests/` — automated tests and validation.
- `scripts/` — safe development and build helpers.

Directories will be added as their first tracked files are implemented.

## Development workflow

Use feature branches and pull requests. Keep `main` stable. Never commit credentials, private keys, personal data, build outputs, firmware images, or local machine configuration.

## Current milestone

**M0 — Repository foundation / M1 — Platform research**

- [x] Create a clean development branch.
- [x] Record Linux as the kernel choice.
- [x] Record Debian ARM64 as the userspace foundation.
- [x] Document Chromebook-first architecture and hardware acceptance criteria.
- [ ] Complete the Tarkin/Skywalker hardware and boot-chain research.
- [ ] Establish a reproducible, non-destructive development environment.
- [x] Add an initial read-only repository foundation check in GitHub Actions.
- [ ] Add subsystem-specific build and test automation as code is introduced.

## Disclaimer

PRESIDENTOS is experimental, not a production operating system. Early code and documentation are subject to change.
