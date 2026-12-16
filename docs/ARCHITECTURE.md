# PRESIDENTOS — initial architecture

**Status:** draft, milestone 0.

## 1. Goals

The first phase is platform research and a reproducible development/build workflow. Hardware boot support is a later milestone, not an assumption.

## 2. Layering

1. **Platform and boot research** — document the target board, boot chain, firmware interfaces, and verified upstream component versions.
2. **Boot integration** — integrate upstream boot components through pinned revisions and documented configuration. Keep experiments isolated.
3. **Kernel and hardware interface** — choose and validate the kernel baseline before writing platform-specific integration.
4. **Core services** — define interfaces for system configuration, logging, device discovery, and service startup.
5. **First Config** — perform first-boot locale, region, keyboard, hostname, network, and local account setup.
6. **Desktop** — provide a graphical session only after base system and input/display paths are validated.
7. **Installer and image assembly** — create reproducible artifacts only after preceding layers pass tests.

## 3. Security requirements

- Credentials remain on the device and are never sent to a PRESIDENTOS remote service.
- Passwords are never written in plaintext to persistent files or logs.
- Use standard operating-system account tools and protected password-hash storage.
- Restrict privileged operations to narrowly scoped, reviewed helpers.
- Do not embed personal configuration, secrets, or device-specific private data in source control.
- Build and test in isolated directories. Routine scripts must not flash firmware or overwrite device storage.

## 4. Third-party components

Coreboot, Depthcharge, trusted firmware, kernel sources, and other upstream components must be tracked by exact upstream URL, version or commit, license, local patches, and reproducible build instructions. Prefer documented source archives or Git submodules where appropriate; do not copy opaque build directories into this repository.

## 5. Development rules

- One subsystem per change where practical.
- Add tests for parsers, configuration, and protocol logic.
- Record architecture decisions in `docs/decisions/`.
- Keep `main` stable; use feature branches and pull requests.
- A successful compilation is not proof of hardware boot compatibility.
- No firmware flashing or destructive storage operations are part of the development workflow.

## 6. First research platform

Initial target: ASUS Tarkin / Google Skywalker / MediaTek MT8189 Chromebook. Board-specific facts must be backed by source documentation and validated before implementation. This target does not imply PRESIDENTOS currently boots on the device.

## 7. Milestones

- **M0 — Foundation:** repository rules, architecture, development environment, CI.
- **M1 — Platform research:** verified hardware inventory, upstream component matrix, license inventory.
- **M2 — Build foundation:** reproducible cross-build checks in isolated output directories.
- **M3 — Minimal system:** kernel and root filesystem integration, tested without writing to the Chromebook.
- **M4 — First Config:** local-only account and device configuration with automated tests.
- **M5 — User session:** display, input, and desktop foundations.
