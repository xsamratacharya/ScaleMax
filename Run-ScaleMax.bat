@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
set "SCALEMAX_EXIT=%errorlevel%"
if not "%SCALEMAX_EXIT%"=="0" pause
exit /b %SCALEMAX_EXIT%
