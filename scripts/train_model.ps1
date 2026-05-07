Write-Host "Training SignBridge model..." -ForegroundColor Green

Set-Location ai/training
..\..\apps\api\venv\Scripts\python train.py
Set-Location ../..

Write-Host "Training complete!" -ForegroundColor Green
