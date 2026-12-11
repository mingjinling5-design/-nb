@echo off
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0rebuild-zip.ps1"
set "rebuild_status=%errorlevel%"
pause
exit /b %rebuild_status%
