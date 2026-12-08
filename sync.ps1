param(
    [string]$HistoryFrom,
    [ValidateRange(1,730)][int]$Days = 30,
    [switch]$SaveKey,
    [string]$ProfileFolder
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$Python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python)) { throw 'Run setup.ps1 first.' }
$Options = @()
if ($ProfileFolder) { $Options += @('--home', $ProfileFolder) }
$SyncOptions = @('sync', '--days', "$Days")
if ($HistoryFrom) { $SyncOptions += @('--history-from', $HistoryFrom) }
if ($SaveKey) { $SyncOptions += '--save-key' }
& $Python -m recovery_health_dashboard @Options @SyncOptions
if ($LASTEXITCODE -ne 0) { throw 'Sync failed. Previously saved data is retained.' }
& $Python -m recovery_health_dashboard @Options open
if ($LASTEXITCODE -ne 0) { throw 'Could not open dashboard.' }
