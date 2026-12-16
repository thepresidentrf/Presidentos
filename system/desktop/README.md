# PRESIDENTOS desktop profile

The graphical profile is an optional XFCE/Xorg session, kept separate from the console-first minimal root filesystem.

## Desktop experience

- Greybird window and GTK theme with Elementary-XFCE icons and DejaVu Sans.
- Full-width bottom panel with the PRESIDENTOS Whisker application menu, running-window list, system tray and clock.
- Thunar file manager, XFCE Terminal, settings, screenshot, notification and power-management tools.
- Élysée background is packaged with a verified checksum and applied at session start.
- LightDM GTK greeter uses the same visual theme and packaged background.
- First Config remains responsible for creating the local user before LightDM is allowed to start. No default account or password is embedded in the image.

## Build selection

The desktop is opt-in: set `DESKTOP_PROFILE=xfce` when running the rootfs builder. The default `minimal` profile stays console-first and does not install or configure a display manager.

## Hardware validation boundary

This is a packaged desktop configuration, not proof that the Chromebook display is supported. A working kernel DRM/display/panel path, input devices, graphics acceleration/fallback, audio, power management, suspend/resume and shutdown still require validation on the actual device before this profile can be considered device-ready.
