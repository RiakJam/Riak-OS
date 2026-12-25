@echo off
cd /d "%~dp0"
start "Riak OS Preview" ".venv\Scripts\pythonw.exe" -m riak_os.desktop
