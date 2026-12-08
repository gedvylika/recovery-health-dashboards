$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python)) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        & py -3.12 -m venv .venv
        if ($LASTEXITCODE -ne 0) { & py -3 -m venv .venv }
    } elseif (Get-Command python -ErrorAction SilentlyContinue) {
        & python -m venv .venv
    } else {
        throw 'Install Python 3.12 from python.org, then reopen PowerShell and rerun setup.'
    }
    if ($LASTEXITCODE -ne 0) { throw 'Could not create Python virtual environment.' }
}
& $Python -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10 or newer required'"
if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 or newer required.' }
Write-Host 'Setup complete. Run sync.ps1 with -SaveKey and your first history date.'
