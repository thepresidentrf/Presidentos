# PRESIDENTOS

PRESIDENTOS is an experimental operating-system project focused initially on researching and validating a supported Chromebook platform.

> **Status:** early design and repository bootstrap. No bootable image or working hardware support is claimed yet.

## Project principles

- Build incrementally, with documented decisions and reproducible steps.
- Keep user accounts, passwords, and personal configuration local to the device.
- Never store passwords in plaintext; use standard protected operating-system credential mechanisms.
- Keep firmware development isolated. Routine development must not write firmware or overwrite device storage.
- Pin and document third-party components and respect their licenses and upstream provenance.
- Test each subsystem before integration.

## Initial research target

ASUS Tarkin Chromebook (Google Skywalker / MediaTek MT8189). Hardware support must be verified against reliable platform documentation before any implementation is considered stable.

## Repository layout

- `docs/` — architecture, decisions, platform research, and build documentation.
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

## Milestone 0 — foundation

- [x] Create a clean development branch.
- [x] Draft initial architecture.
- [ ] Define supported-platform boundaries.
- [ ] Add contribution and security guidance.
- [ ] Establish a reproducible, non-destructive development environment.
- [ ] Add automated checks.

## Disclaimer

PRESIDENTOS is experimental, not a production operating system. Early code and documentation are subject to change.
