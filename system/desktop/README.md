# Optional XFCE desktop profile

The minimal PRESIDENTOS root filesystem remains console-first. This directory defines a separate, optional XFCE/Xorg desktop profile so graphical packages do not inflate or destabilize the base image before Tarkin display support is ready.

## Package set

`packages.txt` lists the initial XFCE, Xorg, LightDM and NetworkManager graphical-session packages. The rootfs builder can install it with `DESKTOP_PROFILE=xfce`; the default `minimal` profile remains unchanged. This profile is packaged and structurally validated, but has not yet been boot-tested on the Chromebook.

## Wallpaper integration

The XFCE autostart entry launches `/usr/lib/presidentos/apply-wallpaper.sh` after the graphical session starts. The script discovers existing XFCE backdrop properties rather than assuming a monitor name, applies the verified Élysée image, and selects zoom mode. Missing wallpaper or XFconf is handled without breaking login.

## Promotion gates

This profile must not become the default image until all of the following are true on the target ASUS Tarkin / Skywalker device:

- the selected kernel has a working DRM/display and panel path;
- keyboard, touchpad and power management work in the graphical session;
- suspend/resume and session shutdown are tested;
- the wallpaper autostart behaves correctly with the actual monitor identifiers;
- the complete desktop profile installs and validates in CI.

Installing XFCE packages in an emulated root filesystem is not evidence that the Chromebook's built-in display is supported. The desktop profile is deliberately separate from the minimal ARM64 rootfs. LightDM is ordered after First Config so the local account is created before graphical login starts.
