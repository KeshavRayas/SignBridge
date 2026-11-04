Write-Host "Starting SignBridge development environment..." -ForegroundColor Green

$root = Split-Path -Parent $PSScriptRoot
$apiDir = Join-Path $root "apps\api"
$webDir = Join-Path $root "apps\web"
$python = Join-Path $apiDir "venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

$backendJob = Start-Job -ScriptBlock {
    param($apiDir, $root, $python)
    Set-Location $apiDir
    $env:PYTHONPATH = $root
    & $python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
} -ArgumentList $apiDir, $root, $python

Start-Sleep -Seconds 3

$frontendJob = Start-Job -ScriptBlock {
    param($webDir)
    Set-Location $webDir
    bun run dev --hostname 0.0.0.0 --port 3000
} -ArgumentList $webDir

Write-Host "Backend starting on http://localhost:8000" -ForegroundColor Cyan
Write-Host "Frontend starting on http://localhost:3000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press Ctrl+C to stop both servers" -ForegroundColor Yellow

try {
    while ($true) {
        Start-Sleep -Seconds 1
    }
} finally {
    Write-Host "Stopping servers..." -ForegroundColor Yellow
    Stop-Job $backendJob, $frontendJob
    Remove-Job $backendJob, $frontendJob
}
