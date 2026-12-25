"""Small, read-only host resource check; no elevation or disk-device access."""
from __future__ import annotations
import ctypes
import os
import platform
from pathlib import Path
import shutil


def host_profile(root: Path) -> dict:
    result = dict(system=platform.system(), architecture=platform.machine(),
                  cpu_threads=os.cpu_count() or 1, python=platform.python_version(),
                  free_disk_gb=round(shutil.disk_usage(root).free / 1024**3, 1),
                  ram_gb=None, available_ram_mb=None)
    if os.name == "nt":
        class Memory(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in ("total", "available", "page", "available_page",
                                                       "virtual", "available_virtual", "extended")]
        memory = Memory()
        memory.length = ctypes.sizeof(memory)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            result.update(ram_gb=round(memory.total / 1024**3, 1),
                          available_ram_mb=int(memory.available / 1024**2))
    elif Path("/proc/meminfo").exists():
        values = {line.split(":")[0]: int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()}
        result.update(ram_gb=round(values["MemTotal"] / 1024**2, 1),
                      available_ram_mb=values.get("MemAvailable", 0) // 1024)
    return result
