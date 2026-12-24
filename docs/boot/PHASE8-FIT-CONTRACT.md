# PRESIDENTIOS Phase 8 — FIT/Depthcharge contract audit

**Status: BLOCKED / NOT BOOTABLE.** This phase adds a fail-closed host-side evidence auditor. It does not generate, sign, package, or install a FIT image.

## Purpose

The FIT selector in Depthcharge is board-specific. A list of candidate compatibles derived from a Tarkin board ID and SKU is not proof that those strings occur in the firmware FIT, nor proof that the active firmware accepts an external boot route.

The FIT audit input format is `presidentos-fit-contract-evidence-v1`. It must be populated only from independently inspected evidence belonging to the exact target firmware build. Unknown values must remain absent or null; do not infer them from a different Chromebook or a generic Tarkin source tree.

## Evidence required

- Exact firmware/FIT provenance and SHA-256.
- Runtime board part, board ID and SKU ID.
- The compatible-priority list established by the exact Depthcharge build.
- FIT default configuration.
- Configuration-to-kernel/FDT references and corresponding image nodes.
- Independent confirmation of the external boot acceptance route.

The auditor checks structural references and compatible matching only. It cannot prove firmware policy, signature acceptance, memory safety, physical USB functionality, or a successful Linux handoff.

## Running

```sh
python3 scripts/audit-fit-contract.py evidence/target-fit-contract.json --report out/fit-audit.json
python3 -m unittest discover -s tests -p 'test_*.py'
```

Use `--require-metadata-match` in a release gate when real evidence is available. Missing or incomplete evidence is reported as BLOCKED. Even a metadata match remains `bootable=false` and `deployable=false`.

## Safety boundary

This phase is host-side and read-only with respect to the Chromebook. It must not read raw internal partitions, write to eMMC, modify firmware, disable verified boot, or flash a bootloader. No whole-disk USB image is produced by this phase.

## Current target notes

The available read-only device-tree evidence identifies board ID 3 and SKU 4101, with Tarkin compatible candidates. These are candidates for comparison, not verified FIT contents. Exact firmware FIT metadata and external-boot acceptance remain unestablished. The CM1406's USB controller and port path also require board-specific validation.
