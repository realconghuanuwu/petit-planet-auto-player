@echo off
cd /d "%~dp0"
powershell -Command "Start-Process pythonw -ArgumentList 'app.py' -WorkingDirectory '%~dp0' -Verb RunAs"
