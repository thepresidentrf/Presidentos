# PRESIDENTOS system base

## Implemented components

The first integrated userspace is assembled from a Debian ARM64 minbase root filesystem.

- systemd is PID 1 and manages system services.
- NetworkManager provides the network service layer.
- udev and kmod provide device-event and kernel-module infrastructure.
- Python 3 runs the local first-boot configuration program.
- First Config creates the first human user only on the target system's first setup; the image builder does not create a personal account.
- `/etc/machine-id` is deliberately empty in the distributable root filesystem so each installed instance can generate its own identity.
- PRESIDENTOS release metadata is kept separately from Debian's `/etc/os-release` so package tooling can still identify the Debian base accurately.

## Identity and branding

The image builder installs `/etc/presidentos-release` and `/etc/issue`. The latter is a console identification banner, not a graphical login screen.

## What is not implemented yet

- No graphical desktop or display manager.
- No PRESIDENTOS application store or update service.
- No Chromebook-specific kernel or device tree.
- No bootable image, partition table, or installer.
- No claim of working display acceleration, audio, wireless, suspend, or battery support.

These features are deliberately separate milestones. A generic desktop stack should not be installed until the target display, GPU, input and power-management paths are understood.
