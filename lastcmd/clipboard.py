from __future__ import annotations

import os
import platform
import shlex
import shutil
import subprocess


def detect_clipboard_command() -> list[str] | None:
    if platform.system() == "Darwin" and shutil.which("pbcopy"):
        return ["pbcopy"]
    if os.environ.get("WAYLAND_DISPLAY") and shutil.which("wl-copy"):
        return ["wl-copy"]
    if shutil.which("xclip"):
        return ["xclip", "-selection", "clipboard"]
    if shutil.which("xsel"):
        return ["xsel", "--clipboard", "--input"]
    if shutil.which("clip.exe"):
        return ["clip.exe"]
    return None


def copy_to_clipboard(text: str, command: list[str] | None = None) -> None:
    command = command or detect_clipboard_command()
    if not command:
        raise RuntimeError("no clipboard command found")
    subprocess.run(command, input=text, text=True, check=True)


def command_from_config() -> list[str] | None:
    configured = os.environ.get("LASTCMD_CLIPBOARD")
    if configured:
        return shlex.split(configured)
    return None
