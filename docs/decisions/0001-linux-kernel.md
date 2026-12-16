# ADR 0001 — Use the Linux kernel

- **Status:** Accepted
- **Date:** 2026-12-16

## Context

PRESIDENTOS is a new operating-system project initially targeting research and development for an ASUS Tarkin / Google Skywalker Chromebook with MediaTek MT8189.

Writing a general-purpose kernel from scratch would greatly expand the scope before the project has a working system. The project needs a maintainable foundation with existing hardware, memory, process, and driver support.

## Decision

PRESIDENTOS will use the upstream Linux kernel as its kernel.

The project will develop its own system integration, userspace services, first-boot configuration, desktop experience, and project-specific tooling around Linux.

## Consequences

- Kernel versions and required patches must be documented and pinned for reproducible builds.
- Hardware support must be verified for the target Chromebook; choosing Linux does not guarantee that the target boots.
- PRESIDENTOS-specific code must remain clearly separated from upstream Linux code.
- Kernel builds and integration tests must run in isolated build directories.
- This decision does not authorize firmware flashing or destructive writes to a device.
