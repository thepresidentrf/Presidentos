# Kernel integration — Phase 1: pinned source baseline

**State:** implementation committed; automated run must still be triggered and pass.  
**Selected upstream snapshot:** linux-next `next-20261210`  
**Pinned commit:** `0caf783ff13f7742f816097f9beab830026a5983`

## What Phase 1 does

`scripts/prepare-kernel-baseline.sh` fetches the exact linux-next commit into a separate, empty output directory. It verifies the commit identity, Linux Makefile, ARM64 build files and linux-next snapshot metadata, then writes a small `kernel-baseline.txt` report.

The script refuses to reuse a non-empty output directory and refuses to place its output inside the PRESIDENTOS checkout. It does not modify the Chromebook, firmware or internal storage.

## Run it in GitHub Actions

Open **Actions → PRESIDENTOS kernel baseline - Phase 1 → Run workflow** on branch `dev/rebuild-from-zero`. The workflow is manual-only and independent of the ARM64 rootfs workflow. It publishes the source identity report as a short-lived artifact.

## Deliberate limits

Phase 1 does not apply mailing-list patches, build a kernel or DTB, or claim Tarkin board support. The exact upstream baseline is pinned first so Phase 2 can reconcile every prerequisite against a reproducible source revision before applying anything.

Next gate: verify the prerequisite patch series and import them in a disposable worktree, stopping on any conflict or revision mismatch.
