param(
    [Parameter(Mandatory=$true)][string]$Repository,
    [string]$ProfileFolder
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python)) { throw 'Run setup.ps1 first.' }
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw 'Install GitHub CLI (winget install GitHub.cli), then run gh auth login.' }
$Options = @()
if ($ProfileFolder) { $Options += @('--home', $ProfileFolder) }
& $Python -m recovery_health_dashboard.review --repository $Repository @Options
if ($LASTEXITCODE -ne 0) { throw 'Review snapshot was not confirmed published.' }
