@echo off
REM Cross-platform Python launcher for AI log hooks (Windows cmd.exe).
REM Tries py -3 -> python -> python3 in order, runs the given script with all args.
REM Exits 0 silently if no Python is found - hooks must never block the AI tool.

where py >nul 2>nul
if not errorlevel 1 (
  py -3 %*
  exit /b
)

where python >nul 2>nul
if not errorlevel 1 (
  python %*
  exit /b
)

where python3 >nul 2>nul
if not errorlevel 1 (
  python3 %*
  exit /b
)

exit /b 0
