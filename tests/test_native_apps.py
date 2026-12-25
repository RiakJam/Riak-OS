from pathlib import Path
from unittest.mock import patch

import pytest

from riak_os.native_apps import NativeApps


def test_native_shortcuts_use_fixed_commands_without_shell(tmp_path):
    apps = NativeApps(tmp_path)
    with patch("riak_os.native_apps.sys.platform", "win32"), patch("riak_os.native_apps.subprocess.Popen") as launch:
        apps.launch("files")
        args, kwargs = launch.call_args
        assert Path(args[0][0]).name == "explorer.exe"
        assert args[0][1] == "shell:UsersFilesFolder"
        assert kwargs == {"cwd": tmp_path, "shell": False}
        with patch.object(apps, "git_home", return_value=tmp_path / "Git"):
            apps.launch("terminal")
        command = launch.call_args.args[0]
        assert Path(command[0]).name == "mintty.exe"
        assert command[-3:] == ["/usr/bin/bash", "--login", "-i"]
        assert "Rk~O | Bash" in command


def test_settings_opens_native_settings_without_a_shell(tmp_path):
    apps = NativeApps(tmp_path)
    with patch("riak_os.native_apps.sys.platform", "win32"), patch("riak_os.native_apps.os.startfile", create=True) as start:
        apps.launch("system_settings")
        start.assert_called_once_with("ms-settings:")


def test_notes_creates_workspace_note_and_preserves_existing_contents(tmp_path):
    apps = NativeApps(tmp_path)
    with patch("riak_os.native_apps.sys.platform", "win32"):
        command = apps.command("notes")
        note = Path(command[1])
        assert note.is_relative_to(tmp_path / ".riak-lab" / "preview-files")
        assert note.read_text() == ""
        note.write_text("Keep my work", encoding="utf-8")
        assert apps.command("notes") == command
        assert note.read_text(encoding="utf-8") == "Keep my work"


def test_unknown_apps_and_unsupported_platform_do_not_launch(tmp_path):
    apps = NativeApps(tmp_path)
    with patch("riak_os.native_apps.sys.platform", "win32"), patch("riak_os.native_apps.subprocess.Popen") as launch:
        with pytest.raises(ValueError):
            apps.launch("anything & arbitrary-command")
        launch.assert_not_called()
    with patch("riak_os.native_apps.sys.platform", "linux"):
        with pytest.raises(OSError):
            apps.command("files")
