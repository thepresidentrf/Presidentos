# Building PRESIDENTOS

## Current build target

The first automated artifact is a **Debian ARM64 root filesystem**, not a bootable Chromebook image. It provides a controlled userspace base on which the board-specific kernel, device tree, Chromebook boot handoff, graphics, audio and peripherals can be integrated.

The initial suite is Debian 13 (trixie). The build uses `mmdebstrap` and installs a minimal system with systemd, NetworkManager, Python 3 and basic administration tools.

## Build requirements

- Linux build host with root privileges
- `mmdebstrap`
- `curl` and `sha1sum` (to fetch and verify the default Élysée wallpaper)
- Internet access to the Debian mirror and Wikimedia Commons
- ARM64 emulation/binfmt support when the build host is not ARM64

Example on a Debian-based build host:

```sh
sudo apt-get update
sudo apt-get install -y mmdebstrap qemu-user-static binfmt-support curl coreutils
sudo ./scripts/build-rootfs.sh
```

The builder downloads the Élysée garden-façade photograph from Wikimedia Commons, verifies its published SHA-1 fingerprint, and installs it at `/usr/share/backgrounds/presidentos/elysee.jpg`. The source and public-domain dedication are documented in `system/wallpaper/README.md`. The default wallpaper path and display mode are recorded in `/etc/presidentos/wallpaper.conf`; the desktop integration will apply it when the desktop environment is added.\n\nThe generated tree is written to `out/rootfs`. The script refuses to overwrite an existing output tree. Set `OUTPUT_DIR` to choose another output location.

## First boot

The root filesystem enables a systemd first-boot service on tty1. It collects language, time zone, keyboard layout, hostname and a local user account. The password is entered interactively and sent directly to `chpasswd`; it is not saved in a project file, build log or remote service. The operating system's password hashing policy stores the protected hash in `/etc/shadow`.

NetworkManager is enabled. The first-boot flow can open `nmtui` when available.

## Important limitations

- No Chromebook kernel is built or bundled yet.
- No Tarkin device tree is bundled yet.
- No verified Chromebook boot image or partition layout is produced.
- The root filesystem has not been tested on the physical Chromebook.
- Do not write this directory or any future image to the Chromebook's internal storage until the board boot chain and recovery plan have been independently validated.

## Validation

Run the Python unit tests with:

```sh
python3 -m unittest discover -s tests -v
```
