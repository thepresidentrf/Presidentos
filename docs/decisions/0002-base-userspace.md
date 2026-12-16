# ADR 0002 — Base userspace: Debian ARM64

**Status:** accepted  
**Date:** 2026-12-16

## Context

PRESIDENTOS must run on the ASUS Tarkin Chromebook (Google Skywalker, MediaTek MT8189) and must be developed in this GitHub repository. The target is an ARM64 Chromebook, not a generic desktop PC.

A generic Debian ARM64 image is not assumed to boot on Tarkin. Chromebook boot integration, the board description, kernel configuration, firmware interfaces, and device support must be validated independently.

## Decision

Use Debian ARM64 as the initial userspace and package-management foundation.

Do not rely on the stock Debian kernel or a generic PC boot flow. Select and integrate a kernel and Chromebook-specific boot path based on verified Tarkin/Skywalker support. Keep the kernel, device tree, boot packaging, and userspace as separately testable layers.

## Rationale

- Debian provides a broad ARM64 package ecosystem and a stable foundation for a complete operating system.
- The userspace can be developed and tested independently of the Chromebook boot path.
- Separating the kernel and boot integration avoids assuming that a standard Debian image supports this Chromebook.

## Consequences

- The first target remains ASUS Tarkin / Google Skywalker / MT8189.
- Hardware support is a release blocker: boot, storage, display, graphics, keyboard, touchpad, networking, audio, battery, suspend, and power management must be tracked and tested.
- Missing drivers or device-tree support must be documented and addressed before claiming the corresponding feature works.
- Build artifacts must be reproducible and produced in isolated directories.
- No firmware flashing or destructive storage operations are part of the development workflow.
- A successful cross-build does not prove that PRESIDENTOS boots on hardware.
