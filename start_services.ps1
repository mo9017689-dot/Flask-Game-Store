# Start fictional payment sandbox (educational use only)
Write-Host "Starting Virtual Card Service on :4000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot\card_service'; pip install -q -r requirements.txt; python run_card_service.py"
Start-Sleep -Seconds 3
Write-Host "Starting Game Store on :5000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PSScriptRoot'; pip install -q -r requirements.txt; python run.py"
