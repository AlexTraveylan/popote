param(
    [switch]$ExposeApi
)

. (Join-Path $PSScriptRoot "_common.ps1")
Update-SessionPath

$wasRunning = [bool](Get-PortOwners @($ApiPort, $FrontPort))
if ($wasRunning) { Stop-Popote }

Push-Location $Root
try {
    git pull --ff-only
    if ($LASTEXITCODE) { throw "git pull a échoué (modifications locales ?)." }
}
finally {
    Pop-Location
}

& (Join-Path $PSScriptRoot "install.ps1") -SkipPrerequisites

if ($wasRunning) {
    & (Join-Path $PSScriptRoot "start-background.ps1") -ExposeApi:$ExposeApi -NoBuild
}
Write-Host "Popote est à jour." -ForegroundColor Green
