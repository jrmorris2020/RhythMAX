@echo off
rem RhythMAX launcher for Windows.
rem With Python installed it starts the small local server (scores are written to the scores folder automatically).
rem Without Python it simply opens the game in your default browser (Chrome or Edge recommended).
setlocal
cd /d "%~dp0"
set "PY="
py -3 -c "import sys" >nul 2>nul
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys" >nul 2>nul
  if not errorlevel 1 set "PY=python"
)
if defined PY (
  echo Starting RhythMAX...
  %PY% server.py
  if errorlevel 1 start "" "%~dp0RhythMAX.html"
) else (
  echo Python was not found - opening RhythMAX directly in your browser.
  start "" "%~dp0RhythMAX.html"
)
endlocal
