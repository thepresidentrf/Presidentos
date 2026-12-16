# Optional XFCE desktop profile

The minimal PRESIDENTOS root filesystem remains console-first. This directory defines a separate, optional XFCE/Xorg desktop profile so graphical packages do not inflate or destabilize the base image before Tarkin display support is ready.

## Visual identity

The initial desktop identity uses the lightweight Greybird GTK/window theme, Elementary-XFCE icon theme, and DejaVu Sans typography. Session autostart helpers apply these through XFCE's supported per-user xfconf settings. The wallpaper helper selects the packaged Élysée background with aspect-preserving zoom.

The design target is a restrained, modern desktop: dark charcoal window chrome, clear light content surfaces, consistent iconography, and a recognizable PRESIDENTOS identity. The standard XFCE panel is configured as a full-width bottom taskbar. Whisker Menu, settings, notifications, Thunar file manager, terminal, and power-management tools are included in the optional profile.

## Package set

`packages.txt` lists the XFCE, Xorg, LightDM, NetworkManager graphical-session, theme, file-manager, settings, and notification packages. The rootfs builder can install it with `DESKTOP_PROFILE=xfce`; the default `minimal` profile remains unchanged.

## Session integration

- `presidentos-wallpaper.desktop` applies the wallpaper and theme when XFCE starts.
- `presidentos-session.desktop` applies the standard bottom-panel geometry.
- LightDM is ordered after First Config so the local account is created before graphical login starts.

These settings use XFCE's normal session and panel components; no custom shell or background service is introduced.

## Hardware reality / promotion gates

This profile is packaged separately and is not yet a Chromebook-ready desktop. It must not become the default image until the selected kernel has a working DRM/display and panel path, keyboard/touchpad and power management work, suspend/resume and shutdown are tested, and the complete profile is validated on the actual device.

Installing XFCE packages in an emulated root filesystem is not evidence that the Chromebook's built-in display is supported. The desktop profile remains separate from the minimal ARM64 rootfs.
