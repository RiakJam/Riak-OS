"""Explicit Windows app shortcuts for the windowed desktop preview."""
import os
from pathlib import Path
import subprocess
import sys

from .sandbox import Sandbox, lab_directory


class NativeApps:
    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.windows = Path(os.environ.get("SystemRoot", "C:/Windows"))

    def git_home(self) -> Path:
        candidates = [Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Git",
                      Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Git",
                      Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local"))) / "Programs/Git"]
        for candidate in candidates:
            if (candidate / "usr/bin/mintty.exe").is_file() and (candidate / "usr/bin/bash.exe").is_file():
                return candidate
        raise OSError("Bash terminal was not found. Install Git for Windows to use Bash in this preview.")

    def command(self, app: str) -> list[str]:
        if sys.platform != "win32":
            raise OSError("Native app shortcuts are available in the Windows preview only.")
        system = self.windows / "System32"
        commands = {
            "files": [str(self.windows / "explorer.exe"), "shell:UsersFilesFolder"],
            "computer": [str(self.windows / "explorer.exe"), "shell:MyComputerFolder"],
            "calculator": [str(system / "calc.exe")],
            "task_manager": [str(system / "Taskmgr.exe")],
        }
        if app == "terminal":
            git = self.git_home()
            return [str(git / "usr/bin/mintty.exe"), "--title", "Rk~O | Bash",
                    "--size", "100,28", "-o", "Font=Consolas", "-o", "FontHeight=12",
                    "-o", "BackgroundColour=20,23,35", "-o", "ForegroundColour=225,229,240",
                    "/usr/bin/bash", "--login", "-i"]
        if app == "notes":
            files = Sandbox(lab_directory(self.workspace) / "preview-files")
            note = files.path("Notes.txt")
            if not note.exists():
                note = files.write_text("Notes.txt", "")
            return [str(system / "notepad.exe"), str(note)]
        if app == "browser":
            choices = [Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")),
                       Path(os.environ.get("ProgramFiles", "C:/Program Files"))]
            for base in choices:
                executable = base / "Microsoft/Edge/Application/msedge.exe"
                if executable.is_file():
                    return [str(executable), "--new-window", "about:blank"]
            raise OSError("Microsoft Edge was not found on this computer.")
        if app not in commands:
            raise ValueError("Unknown desktop application")
        return commands[app]

    def launch(self, app: str):
        if app == "system_settings":
            if sys.platform != "win32":
                raise OSError("Windows Settings is available on Windows only.")
            os.startfile("ms-settings:")
            return None
        options = {}
        if app == "terminal":
            options["env"] = dict(os.environ, CHERE_INVOKING="1", TITLEPREFIX="Rk~O | Bash")
        return subprocess.Popen(self.command(app), cwd=self.workspace, shell=False, **options)


def prepare_icons(workspace: Path) -> Path:
    directory = lab_directory(workspace) / "desktop-icons"
    if sys.platform == "win32" and not all((directory / (name + ".png")).is_file()
                                          for name in ("folder", "note", "calc", "terminal", "bash", "settings", "browser", "task_manager")):
        script = workspace / "scripts/prepare_desktop_icons.ps1"
        powershell = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        try:
            destination = str(directory).replace("'", "''")
            command = "& {\n" + script.read_text(encoding="utf-8") + "\n} -OutputDirectory '" + destination + "'"
            subprocess.run([str(powershell), "-NoProfile", "-NonInteractive", "-Command", command], timeout=20, check=True,
                           capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.SubprocessError):
            # The preview still works if an individual system icon is unavailable.
            pass
    return directory
