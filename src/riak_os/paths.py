"""Workspace paths shared by the CLI and visible development lab."""
from pathlib import Path
import os


def workspace_root() -> Path:
    selected = os.environ.get("RIAK_OS_WORKSPACE")
    if selected:
        return Path(selected).expanduser().resolve()
    source = Path(__file__).resolve().parents[2]
    if (source / "config").is_dir() and (source / "data").is_dir():
        return source
    return Path.cwd().resolve()
