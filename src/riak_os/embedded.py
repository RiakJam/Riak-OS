"""Persistent preview preferences and a real Bash process with streamed output."""
import codecs
import json
import os
from pathlib import Path
import queue
import subprocess
import threading


DEFAULTS = {"palette": "graphite", "clock_24h": True, "show_seconds": False,
            "show_hidden": False, "open_single_click": False, "file_start": "workspace"}


def load_preferences(directory: Path) -> dict:
    try:
        value = json.loads((directory / "desktop-preferences.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return DEFAULTS.copy()
    if not isinstance(value, dict):
        return DEFAULTS.copy()
    result = DEFAULTS.copy()
    if value.get("palette") in ("graphite", "navy", "slate"):
        result["palette"] = value["palette"]
    for key in ("clock_24h", "show_seconds", "show_hidden", "open_single_click"):
        if type(value.get(key)) is bool:
            result[key] = value[key]
    if value.get("file_start") in ("workspace", "home", "riak"):
        result["file_start"] = value["file_start"]
    return result


def save_preferences(directory: Path, preferences: dict):
    temporary = directory / "desktop-preferences.json.tmp"
    temporary.write_text(json.dumps(preferences, indent=2), encoding="utf-8")
    temporary.replace(directory / "desktop-preferences.json")


class BashSession:
    """A persistent command shell; no emulated commands or external terminal window.

    Pipes stream real Bash output. Full-screen TTY applications require a future
    pseudoterminal backend and are not supported by this command-shell view.
    """
    def __init__(self, executable: Path, cwd: Path):
        self.output = queue.Queue()
        self.process = subprocess.Popen(
            [str(executable), "--noprofile", "--norc"], cwd=cwd,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            env=dict(os.environ, TERM="dumb", NO_COLOR="1", CHERE_INVOKING="1", MSYSTEM="MINGW64"),
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            while data := os.read(self.process.stdout.fileno(), 4096):
                self.output.put(decoder.decode(data))
            tail = decoder.decode(b"", final=True)
            if tail:
                self.output.put(tail)
        except (OSError, ValueError):
            pass
        finally:
            self.output.put(None)

    def send(self, command: str):
        if self.process.poll() is not None:
            raise OSError("Bash has exited. Close and reopen Terminal to start another session.")
        self.process.stdin.write((command + "\n").encode("utf-8"))
        self.process.stdin.flush()

    def close(self):
        if self.process.poll() is None:
            if os.name == "nt":
                try:
                    subprocess.run([str(Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32/taskkill.exe"),
                                    "/PID", str(self.process.pid), "/T", "/F"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW, timeout=3)
                except (OSError, subprocess.TimeoutExpired):
                    self.process.terminate()
            else:
                self.process.terminate()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=2)
        self.process.stdin.close()
        self.process.stdout.close()
