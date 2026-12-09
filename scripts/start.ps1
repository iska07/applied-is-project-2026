param([switch]$OpenBrowser)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot/..
$projectPython = Join-Path (Get-Location) '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.13 is required' }
}
& $projectPython -c 'import importlib.util,sys; sys.exit(any(importlib.util.find_spec(m) is None for m in ("fastapi","sqlmodel","streamlit","requests")))'
if ($LASTEXITCODE -ne 0) {
    & $projectPython -m pip install -c requirements-lock.txt -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
}
& $projectPython scripts/bootstrap.py
& $projectPython -m app.seed
if ($LASTEXITCODE -ne 0) { throw 'Database initialization failed' }
New-Item -ItemType Directory -Force artifacts | Out-Null
function Start-FormaService($Name, $Port, $ServiceArgs) {
    $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($listener) {
        $ownerProcess = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
        $expectedCommand = '"' + $projectPython.Replace('/', '\') + '" '
        if (-not $ownerProcess.CommandLine -or -not $ownerProcess.CommandLine.StartsWith($expectedCommand, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Port $Port is already used by another program. Stop that program or choose another port."
        }
        Write-Host "$Name is already running on $Port"
        return $listener.OwningProcess
    }
    $serviceProcess = Start-Process -FilePath $projectPython -ArgumentList $ServiceArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput "artifacts/$Name.log" -RedirectStandardError "artifacts/$Name-error.log"
    return $serviceProcess.Id
}
$serviceIds = @{}
$serviceIds.backend = Start-FormaService 'backend' 8000 @('-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000')
$serviceIds.frontend = Start-FormaService 'frontend' 8501 @('-m','streamlit','run','app/frontend/ui.py','--server.address','127.0.0.1')
if (Test-Path -LiteralPath 'mobile/build/web/index.html') {
    $serviceIds.mobile = Start-FormaService 'mobile' 8080 @('-m','http.server','8080','--bind','127.0.0.1','--directory','mobile/build/web')
}
$serviceIds | ConvertTo-Json | Set-Content artifacts/processes.json
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try {
        $null = Invoke-WebRequest 'http://127.0.0.1:8000/health' -TimeoutSec 2 -UseBasicParsing
        $null = Invoke-WebRequest 'http://127.0.0.1:8501/_stcore/health' -TimeoutSec 2 -UseBasicParsing
        break
    } catch { Start-Sleep -Seconds 1 }
}
if ($attempt -eq 30) { throw 'Servers did not become ready. See artifacts/*-error.log' }
Write-Host 'Web: http://localhost:8501 | API: http://localhost:8000/docs'
Write-Host 'Credentials: admin / ADMIN_PASSWORD from .env'
Write-Host 'Process IDs saved in artifacts/processes.json; stop only those processes after the demonstration.'
if ($OpenBrowser) { Start-Process 'http://localhost:8501' }
