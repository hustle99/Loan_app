param(
    [switch]$SkipInstall,
    [switch]$SkipTrain,
    [int]$BackendPort = 8002,
    [int]$FrontendPort = 5500
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Step {
    param([string]$Message)
    Write-Host ""
    Write-Host "==> $Message" -ForegroundColor Cyan
}

function Stop-PortProcess {
    param([int]$Port)
    $connections = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
    if (-not $connections) {
        return
    }

    $processIds = $connections | Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($processId in $processIds) {
        if ($processId -gt 0) {
            try {
                Stop-Process -Id $processId -Force -ErrorAction Stop
                Write-Host "Stopped process $processId on port $Port"
            } catch {
                Write-Warning "Could not stop process $processId on port $Port"
            }
        }
    }
}

function Wait-ForHttp {
    param(
        [string]$Url,
        [int]$TimeoutSeconds = 45
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 5
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return $true
            }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $root "backend"
$frontendDir = Join-Path $root "frontend"
$venvDir = Join-Path $root ".venv"
$pythonExe = Join-Path $venvDir "Scripts\python.exe"
$pipExe = Join-Path $venvDir "Scripts\pip.exe"
$runDir = Join-Path $root ".run"
$backendLog = Join-Path $runDir "backend-$BackendPort.log"
$frontendLog = Join-Path $runDir "frontend-$FrontendPort.log"
$backendErr = Join-Path $runDir "backend-$BackendPort-error.log"
$frontendErr = Join-Path $runDir "frontend-$FrontendPort-error.log"
$envPath = Join-Path $backendDir ".env"
$envExamplePath = Join-Path $backendDir ".env.example"
$artifactPath = Join-Path $backendDir "ml\artifacts\best_model.pkl"
$datasetPath = Join-Path $root "data\application_train.csv"

Set-Location $root
New-Item -ItemType Directory -Path $runDir -Force | Out-Null

Write-Step "Preparing Python environment"
if (-not (Test-Path $pythonExe)) {
    python -m venv $venvDir
}

if (-not $SkipInstall) {
    & $pythonExe -m pip install --upgrade pip
    & $pipExe install -r (Join-Path $backendDir "requirements.txt")
}

Write-Step "Preparing environment file"
if (-not (Test-Path $envPath)) {
    Copy-Item $envExamplePath $envPath
}

$envContent = Get-Content $envPath -Raw
$envContent = [regex]::Replace($envContent, 'DATABASE_URL=.*', 'DATABASE_URL=sqlite:///./loan_app.db')
Set-Content -Path $envPath -Value $envContent -Encoding UTF8

Write-Step "Checking model artifacts"
if ((-not $SkipTrain) -and (-not (Test-Path $artifactPath))) {
    if (Test-Path $datasetPath) {
        Write-Host "Training ML artifacts because none were found..."
        Push-Location $backendDir
        try {
            & $pythonExe ".\ml\train.py"
        } finally {
            Pop-Location
        }
    } else {
        Write-Warning "Dataset not found at $datasetPath. The app will still run with fallback AI scoring."
    }
}

Write-Step "Stopping old listeners"
Stop-PortProcess -Port $BackendPort
Stop-PortProcess -Port $FrontendPort

Write-Step "Starting backend on port $BackendPort"
Start-Process `
    -FilePath $pythonExe `
    -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$BackendPort" `
    -WorkingDirectory $backendDir `
    -RedirectStandardOutput $backendLog `
    -RedirectStandardError $backendErr | Out-Null

Write-Step "Starting frontend on port $FrontendPort"
Start-Process `
    -FilePath $pythonExe `
    -ArgumentList "-m", "http.server", "$FrontendPort" `
    -WorkingDirectory $frontendDir `
    -RedirectStandardOutput $frontendLog `
    -RedirectStandardError $frontendErr | Out-Null

Write-Step "Waiting for services"
$backendReady = Wait-ForHttp -Url "http://127.0.0.1:$BackendPort/health"
$frontendReady = Wait-ForHttp -Url "http://127.0.0.1:$FrontendPort/index.html"

if (-not $backendReady) {
    Write-Error "Backend did not become ready. See $backendErr"
}

if (-not $frontendReady) {
    Write-Error "Frontend did not become ready. See $frontendErr"
}

Write-Host ""
Write-Host "Application is up." -ForegroundColor Green
Write-Host "Frontend: http://127.0.0.1:$FrontendPort"
Write-Host "Backend : http://127.0.0.1:$BackendPort"
Write-Host "Docs    : http://127.0.0.1:$BackendPort/docs"
Write-Host ""
Write-Host "Credentials:"
Write-Host "Admin       : admin@loanapp.com / Admin@123"
Write-Host "Loan Officer: officer@loanapp.com / Officer@123"
Write-Host "User        : rahul.sharma@gmail.com / User@123"
