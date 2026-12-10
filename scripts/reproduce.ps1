param([switch]$Probe, [switch]$Smoke)
$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $repoRoot
try {
    $pythonExe = Join-Path $repoRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $pythonExe)) { $pythonExe = 'python' }
    & $pythonExe scripts/audit_data.py
    if ($LASTEXITCODE -ne 0) { throw 'Data audit failed' }
    & $pythonExe -m pytest tests -q
    if ($LASTEXITCODE -ne 0) { throw 'Offline tests failed' }
    if ($Probe) { & $pythonExe scripts/preflight.py --probe } else { & $pythonExe scripts/preflight.py }
    if ($LASTEXITCODE -ne 0) { throw 'Preflight failed' }
    if ($Smoke) {
        & $pythonExe -m experiments.run --config experiments/configs/Q1.json --split dev --limit 10 --max-calls 30 --max-total-tokens 300000 --run-tag operator-smoke
        if ($LASTEXITCODE -ne 0) { throw 'Real smoke blocked or incomplete; inspect its manifest' }
    }
} finally { Pop-Location }
