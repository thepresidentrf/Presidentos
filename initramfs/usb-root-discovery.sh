#!/bin/busybox sh
# Shared removable-USB root discovery. Only partition nodes on removable disks
# are eligible; a filesystem must carry both PRESIDENTIOS identity markers.
presidentos_is_block_device() {
  [ -b "$1" ]
}
presidentos_discover_usb_root() {
  sys_block_dir="$1"
  dev_dir="$2"
  newroot="$3"
  max_attempts="${4:-60}"
  root_fstype="${5:-ext4}"
  attempt=0
  while [ "$attempt" -lt "$max_attempts" ]; do
    for disk in "$sys_block_dir"/*; do
      [ -d "$disk" ] || continue
      [ -r "$disk/removable" ] || continue
      [ "$(cat "$disk/removable" 2>/dev/null)" = "1" ] || continue
      for partition in "$disk"/*; do
        [ -f "$partition/partition" ] || continue
        part_name="${partition##*/}"
        candidate="$dev_dir/$part_name"
        presidentos_is_block_device "$candidate" || continue
        if mount -t "$root_fstype" -o ro "$candidate" "$newroot" 2>/dev/null; then
          if [ -x "$newroot/sbin/init" ] && [ -f "$newroot/etc/presidentos-release" ]; then
            printf '%s\n' "$candidate"
            return 0
          fi
          umount "$newroot" 2>/dev/null || return 2
        fi
      done
    done
    attempt=$((attempt + 1))
    [ "$attempt" -lt "$max_attempts" ] && sleep 1
  done
  return 1
}
