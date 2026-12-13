<#
.SYNOPSIS
  CreatorLab one-command dev launcher (Sprint 26.6).

.DESCRIPTION
  Starts the backend (default port 8001) and the frontend dev server (5173)
  against the local SQLite database, detached so closing the launcher shell
  does not kill them. Port 8001 exists because 8000 may be held by other
  local services on this machine; override with -BackendPort.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File scripts/dev.ps1
  powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 -Stop
  powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 -BackendPort 8000
#>
param(
    [switch]$Stop,
    [int]$BackendPort = 8001,
    [int]$FrontendPort = 5173
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

function Stop-Port([int]$Port) {
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($conns) {
        $conns.OwningProcess | Select-Object -Unique | ForEach-Object {
            Stop-Process -Id $_ -Force -ErrorAction SilentlyContinue
            Write-Host "stopped pid $_ (port $Port)"
        }
    }
}

function Test-PortFree([int]$Port) {
    return $null -eq (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

if ($Stop) {
    Stop-Port $BackendPort
    Stop-Port $FrontendPort
    Write-Host "CreatorLab dev servers stopped."
    exit 0
}

# --- environment -----------------------------------------------------------
$env:DATABASE_URL = "sqlite:///$($Root.Replace('\', '/'))/creatorlab.db"
$env:YOUTUBE_REDIRECT_URI = "http://localhost:$BackendPort/api/youtube/oauth/callback"
$env:VITE_API_URL = "http://localhost:$BackendPort"

# Vite reads frontend/.env.local (gitignored); keep it in sync with the port.
$envLocal = Join-Path $Root "frontend\.env.local"
$wantLine = "VITE_API_URL=http://localhost:$BackendPort"
$current = ""
if (Test-Path $envLocal) { $current = Get-Content $envLocal -Raw }
if ($current -notmatch [regex]::Escape($wantLine)) {
    Set-Content -Path $envLocal -Value "# written by scripts/dev.ps1`n$wantLine`n" -Encoding ASCII
    Write-Host "wrote frontend/.env.local -> $wantLine"
}

# --- ports must be free -----------------------------------------------------
foreach ($port in @($BackendPort, $FrontendPort)) {
    if (-not (Test-PortFree $port)) {
        Write-Host "port $port is already in use -- run with -Stop first, or pick another port." -ForegroundColor Yellow
        exit 1
    }
}

# --- start ------------------------------------------------------------------
Write-Host "starting backend on :$BackendPort ..."
Start-Process -FilePath "python" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--app-dir", "backend", "--port", "$BackendPort" `
    -WorkingDirectory $Root -WindowStyle Hidden

Write-Host "starting frontend on :$FrontendPort ..."
Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm --prefix frontend run dev -- --port $FrontendPort --strictPort" `
    -WorkingDirectory $Root -WindowStyle Hidden

# --- wait for backend health ------------------------------------------------
$deadline = (Get-Date).AddSeconds(45)
$healthy = $false
while ((Get-Date) -lt $deadline) {
    try {
        $resp = Invoke-RestMethod -Uri "http://localhost:$BackendPort/health" -TimeoutSec 2
        if ($resp.status -eq "ok") { $healthy = $true; break }
    } catch { Start-Sleep -Milliseconds 800 }
}

Write-Host ""
if ($healthy) {
    Write-Host "CreatorLab is up:" -ForegroundColor Green
} else {
    Write-Host "backend did not answer yet (check with scripts/doctor.py):" -ForegroundColor Yellow
}
Write-Host "  frontend : http://localhost:$FrontendPort/dashboard"
Write-Host "  backend  : http://localhost:$BackendPort/health"
Write-Host "  stop     : powershell -ExecutionPolicy Bypass -File scripts/dev.ps1 -Stop"
