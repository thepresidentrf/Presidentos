# Optional XFCE desktop profile

The minimal PRESIDENTOS root filesystem remains console-first. This directory defines a separate, optional XFCE/Xorg desktop profile so graphical packages do not inflate or destabilize the base image before Tarkin display support is ready.

## Visual identity

The initial desktop identity uses the lightweight Greybird GTK/window theme, Elementary-XFCE icon theme, and DejaVu Sans typography. The session autostart helper applies these through XFCE's supported per-user xfconf settings. It also selects the verified Élysée wallpaper with aspect-preserving zoom when XFCE has created its backdrop properties.

The design target is a restrained, modern desktop: dark charcoal window chrome, clear light content surfaces, consistent iconography, and a recognizable PRESIDENTOS wallpaper. The profile intentionally avoids custom shell replacements and heavy compositing while hardware acceleration is not validated.

## Package set

`packages.txt` lists the initial XFCE, Xorg, LightDM, NetworkManager graphical-session, theme, and icon packages. The rootfs builder can install it with `DESKTOP_PROFILE=xfce`; the default `minimal` profile remains unchanged. This profile is packaged and structurally validated, but has not yet been boot-tested on the Chromebook.

## Wallpaper and session integration

The XFCE autostart entry launches `/usr/lib/presidentos/apply-wallpaper.sh` after the graphical session starts. The script applies the default theme, icon set and font, then discovers existing XFCE backdrop properties rather than assuming a monitor name. Missing wallpaper or XFconf is handled without breaking login.

LightDM is ordered after First Config so the local account is created before graphical login starts.

## Promotion gates

This profile must not become the default image until all of the following are true on the target ASUS Tarkin / Skywalker device:

- the selected kernel has a working DRM/display and panel path;
- keyboard, touchpad and power management work in the graphical session;
- suspend/resume and session shutdown are tested;
- the theme and wallpaper autostart behave correctly in the actual session;
- the complete desktop profile installs and validates in CI.

Installing XFCE packages in an emulated root filesystem is not evidence that the Chromebook's built-in display is supported. The desktop profile is deliberately separate from the minimal ARM64 rootfs.
