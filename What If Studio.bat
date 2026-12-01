@echo off
REM Double-click to open What If Studio. Keep this window open while you use the dashboard; close it to stop.
REM (The daily schedule runs on its own even when this is closed.)
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0run.ps1" studio
if errorlevel 1 pause
