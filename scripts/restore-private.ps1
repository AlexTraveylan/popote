param(
    [Parameter(Mandatory = $true)]
    [string]$Source,
    [switch]$Force
)

. (Join-Path $PSScriptRoot "_common.ps1")

if (-not (Test-Path (Join-Path $Source "back.env"))) {
    $latest = Get-ChildItem $Source -Directory -Filter "popote-private-*" -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending | Select-Object -First 1
    if (-not $latest) { throw "Aucune sauvegarde Popote dans $Source (il faut back.env ou un dossier popote-private-*)." }
    $Source = $latest.FullName
}
Write-Host "Restauration depuis $Source"

$dataDir = Join-Path $BackDir "data"
$database = Join-Path $dataDir "popote.db"
$envFile = Join-Path $BackDir ".env"
if (-not $Force -and (Test-Path $database)) {
    $answer = Read-Host "Une base existe déjà dans back\data. La remplacer ? (o/N)"
    if ($answer -notin @("o", "O", "oui")) { Write-Host "Rien n'a été changé."; return }
}

Stop-Popote
New-Item -ItemType Directory -Force $dataDir | Out-Null

Copy-Item (Join-Path $Source "back.env") $envFile -Force
Write-Host "  back\.env restauré"

$seed = Join-Path $Source "private_seed.json"
if (Test-Path $seed) {
    Copy-Item $seed (Join-Path $dataDir "private_seed.json") -Force
    Write-Host "  back\data\private_seed.json restauré"
}

$backup = Join-Path $Source "popote.db"
if (Test-Path $backup) {
    foreach ($suffix in @("-wal", "-shm")) {
        $stale = "$database$suffix"
        if (Test-Path $stale) { Remove-Item $stale -Force }
    }
    Copy-Item $backup $database -Force
    Write-Host "  back\data\popote.db restauré"
}

Write-Host "Terminé. Relance Popote : .\scripts\start-background.ps1" -ForegroundColor Green
