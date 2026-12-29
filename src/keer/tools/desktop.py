"""Explicitly registered, parameter-validated Windows actions."""

from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import urllib.parse
import webbrowser
from pathlib import Path
from typing import ClassVar

from keer.llm.ollama import Intent


class ToolError(RuntimeError):
    """A requested desktop action was invalid or could not be performed."""


class DesktopTools:
    APPS: ClassVar[set[str]] = {"chrome", "vscode", "notepad", "calculator"}
    FOLDERS: ClassVar[set[str]] = {"downloads", "documents", "desktop", "project"}
    VOLUME: ClassVar[set[str]] = {"up", "down", "mute", "unmute"}
    SCROLL: ClassVar[set[str]] = {"up", "down"}

    def __init__(self, project_dir: Path | None = None) -> None:
        self.project_dir = project_dir or Path(__file__).resolve().parents[3]

    def execute(self, intent: Intent) -> str:
        try:
            if intent.action == "open_app" and intent.target in self.APPS and not intent.url:
                return self.open_app(intent.target)
            if intent.action == "open_folder" and intent.target in self.FOLDERS and not intent.url:
                return self.open_folder(intent.target)
            if intent.action == "open_website" and intent.target == "none":
                return self.open_website(intent.url)
            if intent.action == "volume" and intent.target in self.VOLUME and not intent.url:
                return self.change_volume(intent.target)
            if intent.action == "scroll" and intent.target in self.SCROLL and not intent.url:
                return self.scroll(intent.target)
        except OSError as exc:
            raise ToolError(f"Windows could not complete that action: {exc}") from exc
        raise ToolError("That request is outside KEER's approved actions.")

    def open_app(self, name: str) -> str:
        if sys.platform != "win32":
            raise ToolError("Opening desktop apps is currently supported on Windows only.")
        windows = Path(os.environ.get("WINDIR", r"C:\Windows"))
        local = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
        program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        candidates: dict[str, tuple[Path, ...]] = {
            "notepad": (windows / "System32/notepad.exe",),
            "calculator": (windows / "System32/calc.exe",),
            "chrome": (
                program_files / "Google/Chrome/Application/chrome.exe",
                Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
                / "Google/Chrome/Application/chrome.exe",
                local / "Google/Chrome/Application/chrome.exe",
            ),
            "vscode": (
                local / "Programs/Microsoft VS Code/Code.exe",
                program_files / "Microsoft VS Code/Code.exe",
            ),
        }
        if name not in candidates:
            raise ToolError("That app is not on KEER's allowlist.")
        executable = next((path for path in candidates[name] if path.is_file()), None)
        if executable is None:
            raise ToolError(f"{name} was not found in its standard Windows install location.")
        args = [str(executable)]
        if name == "vscode":
            args.append(str(self.project_dir))
        subprocess.Popen(args, close_fds=True)
        return f"Opened {name}."

    def open_folder(self, name: str) -> str:
        folders = {
            "downloads": Path.home() / "Downloads",
            "documents": Path.home() / "Documents",
            "desktop": Path.home() / "Desktop",
            "project": self.project_dir,
        }
        path = folders.get(name)
        if path is None:
            raise ToolError("That folder is not on KEER's allowlist.")
        if not path.is_dir():
            raise ToolError(f"Folder does not exist: {path}")
        if sys.platform != "win32":
            raise ToolError("Opening folders is currently supported on Windows only.")
        os.startfile(str(path))
        return f"Opened {name}."

    @staticmethod
    def open_website(url: str) -> str:
        try:
            parsed = urllib.parse.urlsplit(url.strip())
            valid = (
                parsed.scheme == "https"
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
                and "\r" not in url
                and "\n" not in url
            )
        except ValueError:
            valid = False
        if not valid:
            raise ToolError("KEER only opens valid HTTPS websites without embedded credentials.")
        if not webbrowser.open_new_tab(url):
            raise ToolError("Windows did not confirm that the website opened.")
        return f"Opened {parsed.hostname}."

    @staticmethod
    def change_volume(direction: str) -> str:
        if sys.platform != "win32":
            raise ToolError("Volume control is currently supported on Windows only.")
        keys = {"up": 0xAF, "down": 0xAE, "mute": 0xAD, "unmute": 0xAD}
        key = keys.get(direction)
        if key is None:
            raise ToolError("Unsupported volume action.")
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.keybd_event(key, 0, 0, 0)
        user32.keybd_event(key, 0, 2, 0)
        return "Volume command sent." if direction != "unmute" else "Mute toggle sent."

    @staticmethod
    def scroll(direction: str) -> str:
        if sys.platform != "win32":
            raise ToolError("Scrolling is currently supported on Windows only.")
        key = {"down": 0x22, "up": 0x21}.get(direction)
        if key is None:
            raise ToolError("Unsupported scroll action.")
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.keybd_event(key, 0, 0, 0)
        user32.keybd_event(key, 0, 2, 0)
        return f"Scrolled {direction}."
