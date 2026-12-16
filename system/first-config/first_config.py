#!/usr/bin/env python3
"""PRESIDENTOS first boot setup.

Passwords are read interactively and passed directly to chpasswd through stdin.
They are never written to a configuration file or sent to a remote service.
"""
from __future__ import annotations

import getpass
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PENDING = Path("/etc/presidentos/first-boot-pending")
LOCALE_GEN = Path("/etc/locale.gen")
HOSTS_FILE = Path("/etc/hosts")


def run(args: list[str], *, input_text: str | None = None) -> None:
    subprocess.run(args, input=input_text, text=True, check=True)


def ask_choice(prompt: str, choices: dict[str, str], default: str) -> str:
    while True:
        print(prompt)
        for key, label in choices.items():
            print(f"  {key}) {label}")
        answer = input(f"Choice [{default}]: ").strip() or default
        if answer in choices:
            return choices[answer]
        print("Invalid choice. Please try again.\n")


def valid_username(value: str) -> bool:
    return bool(re.fullmatch(r"[a-z_][a-z0-9_-]{0,30}", value))


def valid_hostname(value: str) -> bool:
    return (
        len(value) <= 63
        and bool(re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?", value))
    )


def valid_password(value: str) -> bool:
    """Reject short passwords and line separators unsafe for chpasswd input."""
    return len(value) >= 10 and not any(char in value for char in ("\n", "\r", "\0"))


def configure_locale(locale: str) -> None:
    if LOCALE_GEN.exists():
        lines = LOCALE_GEN.read_text(encoding="utf-8").splitlines()
        updated = []
        for line in lines:
            if line.lstrip("# ").startswith(locale + " "):
                line = locale + " UTF-8"
            updated.append(line)
        if not any(line.startswith(locale + " ") for line in updated):
            updated.append(locale + " UTF-8")
        LOCALE_GEN.write_text("\n".join(updated) + "\n", encoding="utf-8")
    run(["locale-gen", locale])
    run(["update-locale", f"LANG={locale}"])


def configure_keyboard(layout: str) -> None:
    keyboard_file = Path("/etc/default/keyboard")
    keyboard_file.write_text(
        f'XKBMODEL="pc105"\nXKBLAYOUT="{layout}"\nXKBVARIANT=""\nXKBOPTIONS=""\n',
        encoding="utf-8",
    )


def configure_hostname(hostname: str) -> None:
    run(["hostnamectl", "set-hostname", hostname])
    hosts_file = HOSTS_FILE
    lines = hosts_file.read_text(encoding="utf-8").splitlines() if hosts_file.exists() else []
    updated = []
    replaced = False
    for line in lines:
        fields = line.split()
        if fields and fields[0] == "127.0.1.1":
            updated.append(f"127.0.1.1\t{hostname}")
            replaced = True
        else:
            updated.append(line)
    if not replaced:
        updated.append(f"127.0.1.1\t{hostname}")
    hosts_file.write_text("\n".join(updated) + "\n", encoding="utf-8")


def create_user() -> None:
    while True:
        username = input("New user name: ").strip().lower()
        if valid_username(username) and username not in {"root", "nobody"}:
            break
        print("Invalid user name. Use lowercase letters, digits, _ or -.\n")

    while True:
        password = getpass.getpass("Password (not displayed): ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            print("Passwords do not match.\n")
        elif not valid_password(password):
            print("Use at least 10 characters and avoid line breaks.\n")
        else:
            break

    for group in ("sudo", "audio", "video", "plugdev"):
        subprocess.run(["groupadd", "--force", group], check=True)
    run([
        "useradd", "--create-home", "--shell", "/bin/bash",
        "--groups", "sudo,audio,video,plugdev", username,
    ])
    # chpasswd applies the system's configured hashing policy and stores only
    # the protected password hash in /etc/shadow. If it fails, remove the
    # newly-created account so First Config can be safely retried.
    try:
        run(["chpasswd"], input_text=f"{username}:{password}\n")
    except subprocess.CalledProcessError:
        subprocess.run(["userdel", "--remove", username], check=False)
        raise
    del password, confirmation
    print(f"Local account '{username}' created.")


def main() -> int:
    if os.geteuid() != 0:
        print("First Config must run as root.", file=sys.stderr)
        return 1
    if not PENDING.exists():
        print("First Config already completed.")
        return 0

    print("\nPRESIDENTOS — First Config\n")
    language = ask_choice("Language:", {"1": "Français", "2": "English"}, "1")
    locale_code = "fr_FR.UTF-8" if language == "Français" else "en_US.UTF-8"
    timezone = ask_choice(
        "Time zone:",
        {"1": "Europe/Paris", "2": "Europe/London", "3": "UTC"},
        "1",
    )
    keyboard = ask_choice(
        "Keyboard layout:", {"1": "French (AZERTY)", "2": "US (QWERTY)"}, "1"
    )
    layout_code = "fr" if keyboard.startswith("French") else "us"

    while True:
        hostname = input("Computer name [presidentos]: ").strip() or "presidentos"
        if valid_hostname(hostname):
            break
        print("Invalid computer name. Use letters, digits and internal hyphens.\n")

    configure_locale(locale_code)
    configure_keyboard(layout_code)
    run(["timedatectl", "set-timezone", timezone])
    configure_hostname(hostname)
    create_user()

    print("\nNetwork setup")
    if shutil.which("nmtui"):
        answer = input("Open NetworkManager text setup now? [y/N]: ").strip().lower()
        if answer in {"y", "yes", "o", "oui"}:
            subprocess.run(["nmtui"], check=False)
    else:
        print("NetworkManager is installed; configure networking after login.")

    PENDING.unlink(missing_ok=True)
    print("\nSetup complete. Restart PRESIDENTOS to start your configured session.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
