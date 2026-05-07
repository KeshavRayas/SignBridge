Write-Host "Setting up SignBridge development environment..." -ForegroundColor Green

Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
Set-Location apps/web
bun install
Set-Location ../..

Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
Set-Location apps/api
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Set-Location ../..

Write-Host "Creating directories..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "ai/inference/piper_models", "ai/datasets", "apps/api/app/trained_models", "ai/training/outputs" | Out-Null

Write-Host "Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Start backend: cd apps/api; .\venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload" -ForegroundColor Cyan
Write-Host "Start frontend: cd apps/web; bun run dev" -ForegroundColor Cyan
