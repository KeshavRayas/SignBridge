Write-Host "Starting SignBridge development environment..." -ForegroundColor Green

$backendJob = Start-Job -ScriptBlock {
    Set-Location "C:\Users\kesha\sign-bridge\apps\api"
    $env:PYTHONPATH = ".."
    .\venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
}

Start-Sleep -Seconds 3

$frontendJob = Start-Job -ScriptBlock {
    Set-Location "C:\Users\kesha\sign-bridge\apps\web"
    bun run dev --hostname 0.0.0.0 --port 3000
}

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
