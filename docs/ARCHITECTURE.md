# PRESIDENTOS — initial architecture

**Status:** draft, milestone 0.  
**Initial target:** ASUS Tarkin / Google Skywalker / MediaTek MT8189.

## 1. Non-negotiable goals

1. PRESIDENTOS must be designed to run on the target Chromebook hardware. Generic ARM64 compatibility alone is insufficient.
2. All project source, documentation, decisions, and build definitions are maintained in the GitHub repository `thepresidentrf/Presidentos`.
3. The `main` branch remains stable; development takes place on dedicated branches.

## 2. Platform strategy

- **Userspace:** Debian ARM64, selected in ADR 0002.
- **Kernel:** Linux, selected in ADR 0001. The exact kernel baseline must be chosen from verified Tarkin/Skywalker support.
- **Boot integration:** Chromebook-specific. Do not assume a generic PC/UEFI boot path or a stock Debian image will boot on Tarkin.
- **Board support:** use verified board descriptions, device-tree sources, firmware interfaces, and driver status for Google Skywalker / ASUS Tarkin.
- Keep userspace, kernel, device tree, and boot packaging as separate, independently testable layers.

Debian is the userspace foundation, not a claim that Debian's stock kernel or installer supports this Chromebook out of the box.

## 3. Layering and milestones

1. **M0 — Repository foundation:** documentation, contribution rules, source provenance, and CI.
2. **M1 — Hardware research:** verified inventory, boot-chain map, upstream component matrix, driver status, and license inventory.
3. **M2 — Build foundation:** reproducible ARM64 cross-build checks in isolated output directories.
4. **M3 — Minimal system:** kernel, device tree, Chromebook boot packaging research, and Debian ARM64 root-filesystem integration. Test without writing to the Chromebook.
5. **M4 — First Config:** language, region, keyboard, hostname, network, and local account setup.
6. **M5 — Hardware and user session:** validate storage, display, graphics, keyboard, touchpad, networking, audio, battery, suspend, and power management; then build the desktop session.
7. **M6 — Image assembly:** reproducible artifacts only after preceding layers pass tests.

## 4. Hardware acceptance criteria

Track each capability as **not researched**, **known unsupported**, **in development**, **build-tested**, or **hardware-tested**:

- Boot chain and kernel handoff
- eMMC / UFS / removable storage as applicable to the exact device
- Display and graphics acceleration
- Keyboard, touchpad, and touchscreen if present
- Wi-Fi and Bluetooth
- Audio, camera, USB, and USB-C
- Battery, charging, thermal management, suspend, and resume

Do not mark a feature working based only on source-code presence or a successful compilation. Do not claim PRESIDENTOS boots until tested on the actual target hardware.

## 5. Security requirements

- Credentials remain on the device and are never sent to a PRESIDENTOS remote service.
- Passwords are never written in plaintext to persistent files or logs.
- Use standard operating-system account tools and protected password-hash storage.
- Restrict privileged operations to narrowly scoped, reviewed helpers.
- Do not embed personal configuration, secrets, or device-specific private data in source control.
- Build and test in isolated directories. Routine scripts must not flash firmware or overwrite device storage.

## 6. Third-party components and reproducibility

Coreboot, Depthcharge, trusted firmware, kernel sources, Debian packages, and other upstream components must be tracked by exact upstream URL, version or commit, license, local patches, and reproducible build instructions. Prefer documented source archives or Git submodules where appropriate; do not copy opaque build directories into this repository.

## 7. Development rules

- One subsystem per change where practical.
- Add tests for parsers, configuration, and protocol logic.
- Record architecture decisions in `docs/decisions/`.
- Keep `main` stable; use feature branches and pull requests.
- A successful compilation is not proof of hardware boot compatibility.
- No firmware flashing or destructive storage operations are part of the development workflow.
