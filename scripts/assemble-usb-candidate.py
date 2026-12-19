#!/usr/bin/env python3
"""Assemble a verified host-side USB candidate bundle; never a boot image."""
from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess, tarfile, tempfile
from pathlib import Path

def one(root: Path, name: str) -> Path:
    found=list(root.rglob(name))
    if len(found)!=1: raise SystemExit(f"expected exactly one {name} under {root}, found {len(found)}")
    if not found[0].is_file() or found[0].stat().st_size==0: raise SystemExit(f"missing/empty {found[0]}")
    return found[0]

def sha(path: Path) -> str:
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--kernel",type=Path,required=True)
    p.add_argument("--rootfs",type=Path,required=True)
    p.add_argument("--initramfs",type=Path,required=True)
    p.add_argument("--ext4",type=Path,required=True)
    p.add_argument("--run-id",required=True)
    p.add_argument("--commit",required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    for d in (a.kernel,a.rootfs,a.initramfs,a.ext4):
        if not d.is_dir(): raise SystemExit(f"artifact directory missing: {d}")
    if a.output.exists(): raise SystemExit(f"refusing to overwrite {a.output}")
    image=one(a.kernel,"Image")
    dtb=one(a.kernel,"mt8189-skywalker-tarkin.dtb")
    modules=one(a.kernel,"modules-root.tar.gz")
    root_tar=one(a.rootfs,"presidentos-rootfs-arm64-xfce.tar.gz")
    initrd=one(a.initramfs,"initramfs-arm64.cpio.gz")
    ext4=one(a.ext4,"presidentos-rootfs-arm64-xfce.ext4")
    ext4_sum=one(a.ext4,"presidentos-rootfs-arm64-xfce.ext4.sha256")
    with tempfile.TemporaryDirectory(prefix="presidentos-usb-candidate-") as td:
        tmp=Path(td); root_tree=tmp/"rootfs-tree"; root_tree.mkdir()
        with tarfile.open(root_tar,"r:gz") as tf:
            tf.extractall(root_tree,filter="data")
        roots=list(root_tree.rglob("presidentos-release"))
        if len(roots)!=1 or roots[0].parent.name!="etc": raise SystemExit("rootfs archive lacks a unique etc/presidentos-release")
        root_dir=roots[0].parent.parent
        phase5=tmp/"phase5"; phase6=tmp/"phase6"
        (phase5/"kernel").mkdir(parents=True); (phase5/"rootfs").mkdir()
        (phase6/"initramfs").mkdir(parents=True)
        shutil.copy2(image,phase5/"kernel/Image")
        shutil.copy2(dtb,phase5/"kernel/mt8189-skywalker-tarkin.dtb")
        shutil.copy2(modules,phase5/"kernel/modules-root.tar.gz")
        subprocess.run(["tar","-C",str(root_dir),"-czf",str(phase5/"rootfs/rootfs-arm64.tar.gz"),"."],check=True)
        shutil.copy2(initrd,phase6/"initramfs/initramfs-arm64.cpio.gz")
        bundle=tmp/"phase7-bundle"
        subprocess.run(["python3","scripts/assemble-phase7.py","assemble",
            "--phase5-dir",str(phase5),"--phase6-dir",str(phase6),
            "--output",str(bundle),"--phase5-run-id",a.run_id,"--phase5-commit",a.commit,
            "--phase6-run-id",a.run_id,"--phase6-commit",a.commit],check=True)
        bundle.mkdir(parents=True,exist_ok=True)
        status=("PRESIDENTOS USB CANDIDATE — HOST ASSEMBLY ONLY\\n"
          "BOOTABLE=NO\\nDEPLOYABLE=NO\\nFLASHABLE=NO\\n"
          "FIRMWARE_MODIFIED=NO\\nCHROMEBOOK_INTERNAL_STORAGE_WRITTEN=NO\\n"
          "EXT4_IMAGE=separate GitHub artifact presidentos-rootfs-arm64-xfce-ext4\\n"
          "FIT_METADATA=UNRESOLVED\\nDEPTHCHARGE_HANDOFF=UNVERIFIED\\n"
          "USB_BOOT_ACCEPTANCE=UNVERIFIED\\n")
        (bundle/"USB-CANDIDATE-STATUS.txt").write_text(status)
        metadata={"format":"presidentos-usb-candidate-v1","run_id":a.run_id,"commit":a.commit,
          "rootfs_ext4":{"artifact":"presidentos-rootfs-arm64-xfce-ext4","filename":ext4.name,
             "size_bytes":ext4.stat().st_size,"sha256":sha(ext4)},
          "rootfs_ext4_published_sha256":ext4_sum.read_text().split()[0],
          "bootable":False,"deployable":False,"fit_metadata":None,
          "depthcharge_handoff":"unverified","usb_boot_acceptance":"unverified"}
        (bundle/"USB-CANDIDATE.json").write_text(json.dumps(metadata,indent=2)+"\\n")
        (bundle/"USB-CANDIDATE-SHA256SUMS").write_text(
          f"{sha(ext4)}  {ext4.name} (separate artifact)\\n")
        a.output.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(bundle,a.output)
    print(f"Host-side USB candidate assembled and verified: {a.output}")
    print("NOT BOOTABLE: firmware FIT/handoff and external-boot acceptance remain unverified.")
if __name__=="__main__": main()
