# Riak OS development workspace

The OS logo is **Rk~O**. The editable wordmark is in `assets/brand/rk-o.svg`.

Double-click **Start Riak Preview.cmd** to open the windowed desktop design preview on Windows.
The local `.venv` must have the package installed (`python -m pip install -e ".[dev]"`).

The preview provides a searchable app launcher, a dock, and built-in applications inside the Riak window:

- Files browses real folders and opens supported text files and PNG/GIF images inside Riak.
- Notes edits and saves text inside this workspace. Files outside it open read-only.
- Calculator evaluates arithmetic; System Monitor shows live host memory and disk information.
- Terminal streams a persistent, real Bash process inside Riak using the installed Git for Windows.
  Commands and `cd` persist across submissions. This is a command-shell view, not a full terminal emulator:
  full-screen TTY programs and terminal control sequences are not supported. Bash runs on Windows, not a Linux kernel.
- Settings saves Riak wallpaper and clock preferences to `.riak-lab/desktop-preferences.json`.
- Every app has internal drag, minimize, maximize, resize, and close controls. Click its dock button to restore it.

Press **F11** for full screen, **Esc** to return to a window, and **Ctrl+Space** for the launcher.
Closing Terminal or the preview stops its Bash session and child processes.
Windows app icons are extracted from the installed applications into `.riak-lab/desktop-icons` locally.
The Rk~O graphic logo is made from vector paths and does not depend on a font.
The preview no longer launches Windows Explorer, Settings, Notepad, or an external terminal.
It does not yet include a web browser, hardware settings, or a complete file-management suite.

This is a design and workflow prototype running on Windows. The eventual Linux-based Riak OS still
requires its own desktop shell, app integration, installer, updates, and hardware validation.
The preview does not install an OS or change disk partitions.

Run the checks with `.venv\Scripts\python.exe -m pytest -q`.
