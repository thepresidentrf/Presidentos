# Building PRESIDENTOS

## Current build targets

The builder produces a Debian 13 (trixie) ARM64 root filesystem. It is not a bootable Chromebook image: the board-specific kernel, device tree, Chromebook boot handoff and hardware drivers remain separate work.

Two profiles are available:

- `minimal` (default): console-first base with systemd, NetworkManager, Python and administration tools.
- `xfce`: the same base plus XFCE, Xorg and LightDM from `system/desktop/packages.txt`. This is a packaging milestone only; it does not prove that the built-in Tarkin display or graphics work.

## Build requirements

- Linux build host with root privileges
- `mmdebstrap`, `curl`, `sha1sum` and `coreutils`
- Internet access to the Debian mirror and Wikimedia Commons
- ARM64 emulation/binfmt support when the build host is not ARM64

Install the build tools on Debian or Ubuntu:

    sudo apt-get update
    sudo apt-get install -y mmdebstrap qemu-user-static binfmt-support curl coreutils

Build the minimal profile:

    sudo ./scripts/build-rootfs.sh

Build the optional XFCE profile in a separate output directory:

    sudo env DESKTOP_PROFILE=xfce OUTPUT_DIR=out-xfce ./scripts/build-rootfs.sh

Accepted values for `DESKTOP_PROFILE` are `minimal` and `xfce`. The builder refuses to overwrite an existing rootfs directory.

Each root filesystem includes `/etc/presidentos/build-info` with its ARM64 architecture, Debian suite, desktop profile, source commit (when supplied by CI), and UTC build timestamp. The validator checks these fields so artifacts can be identified without relying on their filenames.

## Wallpaper

The builder downloads the Élysée garden-façade photograph from Wikimedia Commons, verifies its published SHA-1 fingerprint, and installs it at `/usr/share/backgrounds/presidentos/elysee.jpg`. Source and public-domain dedication are documented in `system/wallpaper/README.md`. The XFCE autostart integration applies it when an XFCE session starts.

## First boot

The root filesystem enables a systemd first-boot service on tty1. The service is ordered before `getty@tty1.service`, uses the tty directly for interactive input, and blocks the normal tty1 login until setup is complete. It collects language, time zone, keyboard layout, hostname and a local user account. Passwords must be at least 10 characters and cannot contain line breaks or NUL characters. A failed password application triggers removal of the just-created account so setup can be retried. The password is entered interactively and sent directly to `chpasswd`; it is not saved in a project file, build log or remote service. The system password policy stores only the protected hash in `/etc/shadow`.

NetworkManager is enabled. The first-boot flow can open `nmtui` when available.

## Validation

Run repository checks:

    bash scripts/check-foundation.sh
    bash -n scripts/build-rootfs.sh scripts/validate-rootfs.sh scripts/presidentos-healthcheck.sh
    python3 -m unittest discover -s tests -v

Validate a built rootfs:

    sudo ./scripts/validate-rootfs.sh out/rootfs

Run the read-only health report on a live PRESIDENTOS system:

    sudo ./scripts/presidentos-healthcheck.sh

The health report includes the kernel, architecture, public device-tree identifiers, build metadata, First Config marker, core service states, a storage summary without serial numbers, and disk usage. It does not modify the device. Review output before sharing it.

The validator checks common system files, the First Config service's one-shot mode and tty1 ordering, and, when it detects XFCE, the session launcher, LightDM and wallpaper autostart integration. Unit tests include negative cases for incorrect First Config terminal settings and account-creation rollback.

## Important limitations

- No Chromebook kernel is built or bundled yet.
- No Tarkin device tree is bundled yet.
- No verified Chromebook boot image or partition layout is produced.
- Neither rootfs profile has been tested on the physical Chromebook.
- The generic Xorg framebuffer package in the optional profile is experimental and is not a substitute for a supported MT8189 display pipeline.
- Do not write this directory or any future image to the Chromebook's internal storage until the board boot chain and recovery plan have been independently validated.
