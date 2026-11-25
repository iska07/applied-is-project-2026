$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot/..
$projectPython = Join-Path (Get-Location) '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    python -m venv .venv
}
& $projectPython -m pip install -c requirements-lock.txt -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
& $projectPython scripts/bootstrap.py
& $projectPython -m app.seed
if ($LASTEXITCODE -ne 0) { throw 'Database initialization failed' }
New-Item -ItemType Directory -Force artifacts | Out-Null
$backend = Start-Process -FilePath $projectPython -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WindowStyle Hidden -PassThru -RedirectStandardOutput artifacts/backend.log -RedirectStandardError artifacts/backend-error.log
$frontend = Start-Process -FilePath $projectPython -ArgumentList '-m','streamlit','run','app/frontend/ui.py','--server.address','127.0.0.1' -WindowStyle Hidden -PassThru -RedirectStandardOutput artifacts/frontend.log -RedirectStandardError artifacts/frontend-error.log
@{backend=$backend.Id; frontend=$frontend.Id} | ConvertTo-Json | Set-Content artifacts/processes.json
Write-Host 'Web: http://localhost:8501 | API: http://localhost:8000/docs'
Write-Host 'Credentials: admin / ADMIN_PASSWORD from .env'
Write-Host 'Process IDs saved in artifacts/processes.json; stop only those processes after the demonstration.'
