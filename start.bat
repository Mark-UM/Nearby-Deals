@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel% equ 0 (
  py -3 scripts\run.py --open %*
) else (
  python scripts\run.py --open %*
)
if errorlevel 1 pause
