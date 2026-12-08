@echo off
setlocal
set "REPORT=%LOCALAPPDATA%\RecoveryHealthDashboard\report\index.html"
if not exist "%REPORT%" (
    echo No dashboard yet. Follow README.md to run the first sync.
    pause
    exit /b 1
)
start "" "%REPORT%"
