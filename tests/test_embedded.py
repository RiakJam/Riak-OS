from pathlib import Path
import queue
import sys
import time

import pytest

from riak_os.embedded import BashSession, DEFAULTS, load_preferences, save_preferences


def test_preferences_persist_and_invalid_values_use_defaults(tmp_path):
    preferences = dict(palette="ocean", clock_24h=False, show_seconds=True)
    save_preferences(tmp_path, preferences)
    assert load_preferences(tmp_path) == preferences
    (tmp_path / "desktop-preferences.json").write_text(
        '{"palette":"invalid", "clock_24h":"false", "show_seconds":0}', encoding="utf-8")
    assert load_preferences(tmp_path) == DEFAULTS
    (tmp_path / "desktop-preferences.json").write_text("broken", encoding="utf-8")
    assert load_preferences(tmp_path) == DEFAULTS


@pytest.mark.skipif(sys.platform != "win32", reason="Uses locally installed Git Bash")
def test_real_bash_streams_output_and_keeps_session_state(tmp_path):
    bash = Path("C:/Program Files/Git/usr/bin/bash.exe")
    if not bash.is_file():
        pytest.skip("Git Bash is not installed")
    session = BashSession(bash, tmp_path)
    try:
        session.send("cd /; RK_PREVIEW_VALUE=retained")
        session.send("printf 'state:%s:%s\\n' \"$PWD\" \"$RK_PREVIEW_VALUE\"")
        output = ""
        deadline = time.monotonic() + 10
        while "state:/:retained" not in output and time.monotonic() < deadline:
            try:
                chunk = session.output.get(timeout=1)
            except queue.Empty:
                continue
            if chunk is None:
                break
            output += chunk
        assert "state:/:retained" in output
    finally:
        session.close()
    assert session.process.poll() is not None
