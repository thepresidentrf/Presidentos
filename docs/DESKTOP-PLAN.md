# Desktop environment plan

## Goal

Provide a usable graphical desktop on the ASUS Tarkin / Skywalker Chromebook (MT8189), while keeping the base image small enough for Chromebook-class hardware.

## Current decision

The desktop target is **XFCE on X11**, installed as a distinct layer above the Debian ARM64 base. This is a packaging and integration target, not a claim that the current kernel can drive the built-in panel.

Reasons:
- XFCE is comparatively lightweight and modular.
- X11 gives us a conservative first desktop integration target while the MT8189 display stack is still being brought up.
- The wallpaper and appearance are managed through XFCE's supported session settings, not by assuming that placing files in the root filesystem changes the active desktop.

## Implemented desktop appearance

The optional XFCE profile now includes:
- Greybird GTK and window-manager theme;
- Elementary-XFCE icon theme;
- DejaVu Sans interface typography;
- session autostart applying those preferences through xfconf;
- the verified Élysée wallpaper, selected with aspect-preserving zoom.

This is a first visual baseline, not a finished custom desktop shell. The XFCE panel, application menu, launcher layout, notifications, and settings pages still need a later design/integration pass.

## Hardware reality / blocking dependencies

The Tarkin device-tree series describes initial board support for debug UART, eMMC/SD, PMIC, EC, keyboard, battery, TPM, trackpad and Type-C. Its authors explicitly leave display, GPU, audio, USB, UFS and PCIe out pending SoC-side support. The v2 series is based on linux-next and depends on the Genio 520/720-EVK MT8189 work; it is not evidence that the full display path is already upstream.

Therefore:
- Do not mark the graphical desktop as working merely because XFCE packages install.
- Do not assume a generic framebuffer or GPU driver matches this Chromebook panel.
- Do not select a final kernel config or claim hardware acceleration until the required DRM/display, panel, power-domain, clock and GPU dependencies are identified and validated.
- Keep a text-console/rootfs milestone independent from the graphical-desktop milestone.

## Planned integration

1. Keep XFCE, Xorg and LightDM as an optional desktop package set.
2. Keep the desktop package set separate from the minimal rootfs so it can be built and tested independently.
3. Add a first-login session configuration for the default PRESIDENTOS appearance.
4. Apply the wallpaper and theme through XFCE's supported settings mechanism when the graphical session starts.
5. Enable the display manager only in a desktop image profile; the minimal image remains console-first.
6. Add package-presence, session-configuration and wallpaper-path checks to CI.
7. Only promote the desktop profile to a Chromebook test candidate after the Tarkin display pipeline is supported by the selected kernel and validated on actual hardware.

## Acceptance criteria

- The minimal ARM64 rootfs still builds without desktop packages.
- The optional desktop profile installs cleanly in CI.
- The login manager and XFCE session configuration are internally consistent.
- The Élysée wallpaper and visual theme are selected by XFCE.
- The built-in display, input devices, suspend/resume and graphics are separately validated on Tarkin before claiming a working desktop.

## Research references

- Tarkin v2 device-tree series (11 December 2026): https://lore-kernel.gnuweeb.org/linux-mediatek/20261211133756.18950-4-sinha.aryan03%40gmail.com/T/
- Tarkin initial-support scope and explicitly excluded display/GPU blocks: https://lkml.iu.edu/2612.1/10730.html
- Genio 520/720-EVK MT8189 series is a dependency, not proof of Chromebook panel support: https://lkml.iu.edu/2612.1/10291.html

## Status

Initial XFCE visual defaults are implemented in the optional profile. The profile still needs CI validation and actual-device display/input testing. It is not enabled in the minimal image and is not yet a Chromebook-ready desktop.
