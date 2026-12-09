@echo off
rem Starts specdesk: the server (minimized window, close it to stop) and the desktop client.
rem Run it from spec-desk\ inside a project: the folder above is the project.
cd /d "%~dp0"
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8731 -State Listen -ErrorAction SilentlyContinue) { exit 0 } else { exit 1 }"
if errorlevel 1 (
  echo Starting the specdesk server...
  start "specdesk server" /min cmd /c "uv run python -m specdesk"
  timeout /t 4 /nobreak >nul
)
if not exist "desktop\bin\Release\net9.0\SpecdeskDesk.dll" (
  echo Building the client, one moment...
  dotnet build desktop -c Release
)
start "" dotnet "desktop\bin\Release\net9.0\SpecdeskDesk.dll"
