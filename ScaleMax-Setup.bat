@echo off
setlocal
title ScaleMax Setup
echo.
echo   ScaleMax setup shuru ho raha hai (internet chahiye)...
echo   Keep this file in the ScaleMax source folder with install.ps1.
echo.
if not exist "%~dp0install.ps1" (
    echo   install.ps1 was not found.
    pause
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
pause
