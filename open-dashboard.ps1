param([switch]$Hrv, [string]$ProfileFolder)
$ErrorActionPreference = 'Stop'
$Folder = if ($ProfileFolder) { $ProfileFolder } else { Join-Path $env:LOCALAPPDATA 'RecoveryHealthDashboard' }
$Page = if ($Hrv) { 'hrv.html' } else { 'index.html' }
$Path = Join-Path (Join-Path $Folder 'report') $Page
if (-not (Test-Path -LiteralPath $Path)) { throw 'No dashboard yet. Run sync.ps1 first.' }
Start-Process -FilePath $Path
