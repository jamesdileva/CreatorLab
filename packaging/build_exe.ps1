<#
.SYNOPSIS
  Build the portable CreatorLab.exe bundle (PyInstaller onedir, Sprint 26.8).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File packaging/build_exe.ps1
  powershell -ExecutionPolicy Bypass -File packaging/build_exe.ps1 -SkipNpm -SkipFfmpeg

.DESCRIPTION
  1. Builds the frontend (frontend/dist) unless -SkipNpm.
  2. Stages ffmpeg/ffprobe + DLLs from PATH (minus ffplay) unless -SkipFfmpeg.
  3. Installs PyInstaller if missing, then builds packaging/CreatorLab.spec.
  Output: packaging/dist/CreatorLab/CreatorLab.exe (+ _internal/).
  Run it: double-click the exe, or from a shell. Data lands in CreatorLabData/.
#>
param(
    [switch]$SkipNpm,
    [switch]$SkipFfmpeg,
    [switch]$SkipSeed
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

if (-not $SkipNpm) {
    # Packaged UI is served by the backend itself -> bake a RELATIVE api base
    # (empty VITE_API_URL) so calls are same-origin on any host/port.
    # .env.local (written by scripts/dev.ps1 for Vite dev) is restored after.
    Write-Host "building frontend (same-origin api base)..."
    $envLocal = Join-Path $Root "frontend\.env.local"
    $hadEnvLocal = Test-Path $envLocal
    $originalEnvLocal = ""
    if ($hadEnvLocal) { $originalEnvLocal = Get-Content $envLocal -Raw }
    try {
        Set-Content -Path $envLocal -Value "VITE_API_URL=`n" -Encoding ASCII
        npm --prefix (Join-Path $Root "frontend") run build
        if ($LASTEXITCODE -ne 0) { throw "frontend build failed" }
    } finally {
        if ($hadEnvLocal) {
            Set-Content -Path $envLocal -Value $originalEnvLocal -Encoding ASCII
        } else {
            Remove-Item $envLocal -Force -ErrorAction SilentlyContinue
        }
    }
}

$stageBin = Join-Path $Root "packaging\stage\ffmpeg\bin"
if ($SkipFfmpeg) {
    if (Test-Path (Join-Path $Root "packaging\stage\ffmpeg")) {
        Remove-Item (Join-Path $Root "packaging\stage\ffmpeg") -Recurse -Force
    }
    Write-Host "skipping ffmpeg staging (lean bundle: ffmpeg must be on PATH)"
} else {
    $ff = Get-Command ffmpeg -ErrorAction SilentlyContinue
    if (-not $ff) { throw "ffmpeg not on PATH (or pass -SkipFfmpeg for a lean bundle)" }
    $srcBin = Split-Path -Parent $ff.Source
    New-Item -ItemType Directory -Force -Path $stageBin | Out-Null
    Get-ChildItem $srcBin -File | Where-Object { $_.Name -notlike "ffplay*" } | ForEach-Object {
        Copy-Item $_.FullName (Join-Path $stageBin $_.Name) -Force
    }
    Write-Host "staged ffmpeg from $srcBin"
}

# Stage first-run seed data (Sprint 26.8.2): current DB copy + render finals
# (final.mp4/captions.srt/manifest.json per render; scene intermediates skipped).
$seedDir = Join-Path $Root "packaging\stage\seed"
if ($SkipSeed) {
    if (Test-Path $seedDir) { Remove-Item $seedDir -Recurse -Force }
    Write-Host "skipping seed staging (exe starts with an empty data dir)"
} else {
    New-Item -ItemType Directory -Force -Path (Join-Path $seedDir "media\generated") | Out-Null
    $dbPath = Join-Path $Root "creatorlab.db"
    if (Test-Path $dbPath) {
        Copy-Item $dbPath (Join-Path $seedDir "creatorlab.db") -Force
        Write-Host "staged seed database ($dbPath)"
    } else {
        Write-Host "no creatorlab.db to stage (exe seeds creators on first run)" -ForegroundColor Yellow
    }
    $mediaSrc = Join-Path $Root "media\generated"
    $copied = 0
    if (Test-Path $mediaSrc) {
        Get-ChildItem $mediaSrc -Recurse -File |
            Where-Object { $_.Name -in @("final.mp4", "captions.srt", "manifest.json") } |
            ForEach-Object {
                $rel = $_.FullName.Substring($mediaSrc.Length).TrimStart('\')
                $dst = Join-Path $seedDir ("media\generated\" + $rel)
                New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dst) | Out-Null
                Copy-Item $_.FullName $dst -Force
                $copied++
            }
    }
    Write-Host "staged $copied seed media file(s)"
}

# Build in a clean venv: the global environment may contain unrelated heavy
# packages (torch, polars, ...) that PyInstaller would otherwise drag in.
$VenvPython = Join-Path $Root "packaging\.venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Host "creating clean build venv (packaging/.venv)..."
    python -m venv (Join-Path $Root "packaging\.venv")
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -r (Join-Path $Root "backend\requirements.txt") pyinstaller
    if ($LASTEXITCODE -ne 0) { throw "venv install failed" }
}

Write-Host "building CreatorLab.exe (PyInstaller onedir)..."
& $VenvPython -m PyInstaller --noconfirm --clean `
    --distpath (Join-Path $Root "packaging\dist") `
    --workpath (Join-Path $Root "packaging\build") `
    (Join-Path $Root "packaging\CreatorLab.spec")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

$outDir = Join-Path $Root "packaging\dist\CreatorLab"
$sizeMb = [math]::Round(((Get-ChildItem $outDir -Recurse -File | Measure-Object Length -Sum).Sum) / 1MB)
Write-Host ""
Write-Host "done: $outDir\CreatorLab.exe  (~$sizeMb MB total)" -ForegroundColor Green
Write-Host "run it, then open http://localhost:8001/dashboard (browser auto-opens)"
