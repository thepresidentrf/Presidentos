# Desktop environment plan

## Goal

Provide a usable graphical desktop on the ASUS Tarkin / Skywalker Chromebook (MT8189), while keeping the base image small enough for Chromebook-class hardware.

## Current decision

The desktop target is **XFCE on X11**, installed as a distinct layer above the Debian ARM64 base. This is a packaging and integration target, not a claim that the current kernel can drive the built-in panel.

Reasons:
- XFCE is comparatively lightweight and modular.
- X11 gives us a conservative first desktop integration target while the MT8189 display stack is still being brought up.
- The wallpaper is managed through the desktop settings layer, not by assuming that placing a JPEG in the root filesystem changes the active desktop.

## Hardware reality / blocking dependencies

The Tarkin device-tree series describes initial board support for debug UART, eMMC/SD, PMIC, EC, keyboard, battery, TPM, trackpad and Type-C. Its authors explicitly leave display, GPU, audio, USB, UFS and PCIe out pending SoC-side support. The v2 series is based on linux-next and depends on the Genio 520/720-EVK MT8189 work; it is not evidence that the full display path is already upstream.

Therefore:
- Do not mark the graphical desktop as working merely because XFCE packages install.
- Do not assume a generic framebuffer or GPU driver matches this Chromebook panel.
- Do not select a final kernel config or claim hardware acceleration until the required DRM/display, panel, power-domain, clock and GPU dependencies are identified and validated.
- Keep a text-console/rootfs milestone independent from the graphical-desktop milestone.

## Planned integration

1. Add XFCE, Xorg and a display manager as an optional desktop package set.
2. Keep the desktop package set separate from the minimal rootfs so it can be built and tested independently.
3. Add a first-login session configuration for the default PRESIDENTOS appearance.
4. Apply `/usr/share/backgrounds/presidentos/elysee.jpg` through XFCE's supported desktop settings mechanism when the graphical session starts.
5. Enable the display manager only in a desktop image profile; the minimal image remains console-first.
6. Add package-presence, session-configuration and wallpaper-path checks to CI.
7. Only promote the desktop profile to a Chromebook test candidate after the Tarkin display pipeline is supported by the selected kernel and validated on actual hardware.

## Acceptance criteria

- The minimal ARM64 rootfs still builds without desktop packages.
- The optional desktop profile installs cleanly in CI.
- The login manager and XFCE session configuration are internally consistent.
- The Élysée wallpaper is present and selected by XFCE.
- The built-in display, input devices, suspend/resume and graphics are separately validated on Tarkin before claiming a working desktop.

## Research references

- Tarkin v2 device-tree series (11 December 2026): https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
- Tarkin initial-support scope and explicitly excluded display/GPU blocks: https://lkml.iu.edu/2612.1/10730.html
- Genio 520/720-EVK MT8189 series is a dependency, not proof of Chromebook panel support: https://lkml.iu.edu/2612.1/10291.html

## Status

Planning only. No desktop packages are installed in the minimal rootfs yet. The kernel/display dependency audit is a prerequisite to enabling this profile by default.
