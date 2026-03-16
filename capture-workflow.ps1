param(
    [switch]$StartApp,
    [switch]$Headed
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonExe = Join-Path $root ".venv\Scripts\python.exe"
$pipExe = Join-Path $root ".venv\Scripts\pip.exe"

Set-Location $root

if ($StartApp) {
    powershell -ExecutionPolicy Bypass -File .\run-app.ps1 -SkipTrain
}

if (-not (Test-Path $pythonExe)) {
    python -m venv .venv
}

& $pythonExe -m pip install --upgrade pip
& $pipExe install -r .\backend\requirements.txt
& $pythonExe -m playwright install chromium

$arguments = @(".\ui_capture.py", "--frontend-url", "http://127.0.0.1:5500", "--backend-url", "http://127.0.0.1:8002")
if ($Headed) {
    $arguments += "--headed"
}

& $pythonExe @arguments
