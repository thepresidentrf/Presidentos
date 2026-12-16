# Kernel integration — upstream patch and full-build workflow

The reproducible integration workflow is `.github/workflows/kernel-integration-build.yml`. It is manual-only because it downloads a large upstream Linux tree, retrieves mailing-list patch series, and performs a full ARM64 compile.

## Pipeline

1. Fetch the exact linux-next `next-20261210` source commit.
2. Retrieve the required MT8189 pinmux, timer, UART, XS-PHY and XHCI binding patches with `b4`.
3. Retrieve MT8189 USB v3, Genio 520/720 MT8189 v4 and Tarkin/Skywalker v2.
4. Apply each patch in a disposable CI checkout. A patch already represented in the source is skipped only when its reverse diff check succeeds. A patch that neither applies nor matches an existing change stops the workflow.
5. Run the Tarkin source-tree audit.
6. Build ARM64 `Image`, modules and the Tarkin DTB in a separate output directory.
7. Stage modules and upload the build report, checksums and artifacts.

## Run

On branch `dev/rebuild-from-zero`, open **Actions → PRESIDENTOS Tarkin kernel integration and build → Run workflow**.

## What success means

A successful run establishes that the pinned source plus the recorded upstream patch series can be integrated and compiled in CI. It does not establish that the generated kernel boots on the Chromebook. The current Tarkin DTS series explicitly has a limited peripheral scope; display, GPU, audio, Chromebook USB wiring, UFS and PCIe still need separate board-specific work and validation.

The workflow does not modify firmware, alter the Chromebook boot chain, or write to Chromebook storage.
